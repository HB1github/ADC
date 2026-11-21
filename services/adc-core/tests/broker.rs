use adc_core::audit::sign::{Ed25519Signer, Ed25519Verifier};
use adc_core::audit::verify::verify_chain;
use adc_core::audit::AuditLog;
use adc_core::broker::Broker;
use ed25519_dalek::SigningKey;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::TcpListener;
use std::os::unix::net::{UnixListener, UnixStream};

const CRED: &str = "Broker-Dummy-Cred-4711!";

/// Mock-Dienst: gibt Header-Echo zurueck (damit der Broker-Filter pruefbar ist) und merkt sich den Auth-Header.
fn mock_server() -> (String, std::sync::mpsc::Receiver<String>) {
    let l = TcpListener::bind("127.0.0.1:0").unwrap();
    let addr = l.local_addr().unwrap().to_string();
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        for s in l.incoming().flatten() {
            let mut s = s;
            let mut buf = [0u8; 2048];
            let n = s.read(&mut buf).unwrap_or(0);
            let req = String::from_utf8_lossy(&buf[..n]).to_string();
            let auth = req
                .lines()
                .find(|l| l.starts_with("Authorization:"))
                .unwrap_or("")
                .to_string();
            let _ = tx.send(auth.clone());
            let body = format!("{{\"items\":[1,2,3],\"debug\":\"{auth}\"}}");
            let _ = write!(
                s,
                "HTTP/1.0 200 OK\r\nContent-Length: {}\r\n\r\n{body}",
                body.len()
            );
        }
    });
    (addr, rx)
}

fn ask(sock: &std::path::Path, req: &str) -> serde_json::Value {
    let mut s = UnixStream::connect(sock).unwrap();
    writeln!(s, "{req}").unwrap();
    let mut line = String::new();
    BufReader::new(s).read_line(&mut line).unwrap();
    serde_json::from_str(&line).unwrap()
}

#[test]
fn broker_allowlist_filter_and_audit() {
    let (host, seen) = mock_server();
    let d = tempfile::tempdir().unwrap();
    let cfg = format!(
        "{{\"tools\":{{\"mock_get\":{{\"host\":\"{host}\",\"credential\":\"k1\",\"paths\":[\"/items\"],\"max_class\":\"Confidential\"}}}}}}"
    );
    let creds = format!("{{\"k1\":\"{CRED}\"}}");
    let broker = Broker::from_json(&cfg, &creds).unwrap();
    let mut seed = [0u8; 32];
    getrandom::fill(&mut seed).unwrap();
    let key = SigningKey::from_bytes(&seed);
    let path = d.path().join("audit.db");
    let sock = d.path().join("b.sock");
    let listener = UnixListener::bind(&sock).unwrap();
    let log = AuditLog::open(&path).unwrap();
    let signer = Ed25519Signer::new(key.clone());
    let sock2 = sock.clone();
    let client = std::thread::spawn(move || {
        let ok = ask(
            &sock2,
            r#"{"tool":"mock_get","path":"/items","class":"Internal","run_id":"r1"}"#,
        );
        let bad_path = ask(
            &sock2,
            r#"{"tool":"mock_get","path":"/admin","class":"Internal","run_id":"r1"}"#,
        );
        let bad_tool = ask(
            &sock2,
            r#"{"tool":"shell","path":"/items","class":"Internal","run_id":"r1"}"#,
        );
        let too_high = ask(
            &sock2,
            r#"{"tool":"mock_get","path":"/items","class":"Restricted","run_id":"r1"}"#,
        );
        let no_class = ask(
            &sock2,
            r#"{"tool":"mock_get","path":"/items","run_id":"r1"}"#,
        );
        (ok, bad_path, bad_tool, too_high, no_class)
    });
    broker.serve(&listener, &log, &signer, Some(5));
    let (ok, bad_path, bad_tool, too_high, no_class) = client.join().unwrap();

    assert_eq!(ok["ok"], true);
    let body = ok["body"].as_str().unwrap();
    assert!(body.contains("items"), "{body}");
    assert!(
        !body.contains(CRED),
        "Credential darf nie beim Aufrufer ankommen: {body}"
    );
    assert_eq!(ok["filtered"], true);
    assert!(
        seen.recv().unwrap().contains(CRED),
        "Mock-Dienst muss das Credential erhalten haben"
    );
    for (r, why) in [
        (&bad_path, "path_not_allowed"),
        (&bad_tool, "tool_not_allowed"),
        (&too_high, "class_too_high"),
        (&no_class, "missing_or_unknown_class"),
    ] {
        assert_eq!(r["ok"], false);
        assert_eq!(r["error"], format!("denied:{why}"));
    }
    assert!(
        seen.try_recv().is_err(),
        "abgelehnte Aufrufe duerfen den Dienst nicht erreichen"
    );

    let conn = rusqlite::Connection::open(&path).unwrap();
    let rows: Vec<(String, String)> = conn
        .prepare("SELECT event_type, payload FROM audit ORDER BY seq")
        .unwrap()
        .query_map([], |r| Ok((r.get(0)?, r.get(1)?)))
        .unwrap()
        .flatten()
        .collect();
    assert_eq!(rows.len(), 5);
    assert!(rows.iter().all(|(e, _)| e == "broker_call"));
    assert!(rows
        .iter()
        .all(|(_, p)| !p.contains(CRED) && !p.contains("/items\"")));
    verify_chain(&path, &Ed25519Verifier::new(key.verifying_key())).unwrap();
}

mod brain_tools {
    use adc_core::audit::sign::{Ed25519Signer, Ed25519Verifier};
    use adc_core::audit::verify::verify_chain;
    use adc_core::audit::AuditLog;
    use adc_core::brain::index_vault;
    use adc_core::broker::Broker;
    use adc_core::router::client::{ClientError, LlmClient};
    use ed25519_dalek::SigningKey;
    use std::fs;

    struct Embedder;
    impl LlmClient for Embedder {
        fn endpoint(&self) -> &str {
            "http://127.0.0.1:1"
        }
        fn generate(&self, _m: &str, _p: &str) -> Result<String, ClientError> {
            Err(ClientError("unused".into()))
        }
        fn embed(&self, _m: &str, input: &str) -> Result<Vec<f32>, ClientError> {
            let mut v = vec![0f32; 64];
            for w in input.to_lowercase().split(|c: char| !c.is_alphanumeric()) {
                if !w.is_empty() {
                    let h = w
                        .bytes()
                        .fold(7usize, |a, b| a.wrapping_mul(31).wrapping_add(b as usize));
                    v[h % 64] += 1.0;
                }
            }
            Ok(v)
        }
    }

    fn note(root: &std::path::Path, rel: &str, class: &str, body: &str) {
        let p = root.join(rel);
        fs::create_dir_all(p.parent().unwrap()).unwrap();
        fs::write(
            p,
            format!("---\ndata_class: {class}\nowner: board\nsource: Test\nupdated: 2026-11-21\n---\n{body}"),
        )
        .unwrap();
    }

    #[test]
    fn brain_search_and_read_respect_class_limit_and_audit_without_plaintext() {
        let d = tempfile::tempdir().unwrap();
        let (vault, index, audit) = (
            d.path().join("v"),
            d.path().join("i.db"),
            d.path().join("a.db"),
        );
        note(
            &vault,
            "10-Operations/p.md",
            "Internal",
            "# Prozess\nDer Kaffee wird montags nachbestellt.\n",
        );
        note(
            &vault,
            "03-Legal/v.md",
            "Restricted",
            "# Vergleich\nVergleichssumme Rechtsstreit Mandant.\n",
        );
        let mut seed = [0u8; 32];
        getrandom::fill(&mut seed).unwrap();
        let key = SigningKey::from_bytes(&seed);
        let (log, signer) = (
            AuditLog::open(&audit).unwrap(),
            Ed25519Signer::new(key.clone()),
        );
        index_vault(&vault, &index, &Embedder, "bge-m3", &log, &signer).unwrap();
        let cfg = format!(
            "{{\"brain\":{{\"index\":\"{}\",\"vault\":\"{}\",\"max_class\":\"Internal\",\"model\":\"bge-m3\"}}}}",
            index.display(),
            vault.display()
        );
        let mut broker = Broker::from_json(&cfg, "{}").unwrap();
        broker.set_embedder(Box::new(Embedder));
        let ask = |r: &str| broker.handle(r, &log, &signer).unwrap();

        let s = ask(
            r#"{"tool":"brain.search","query":"Vergleichssumme Rechtsstreit Kaffee","k":5,"class":"Internal","run_id":"r1"}"#,
        );
        assert_eq!(s["ok"], true);
        let hits = s["hits"].as_array().unwrap();
        assert!(!hits.is_empty());
        assert!(hits.iter().all(|h| h["class"] != "Restricted"), "{s}");
        assert!(hits.iter().all(|h| h["path"] != "03-Legal/v.md"));

        let too_high =
            ask(r#"{"tool":"brain.search","query":"x","class":"Restricted","run_id":"r1"}"#);
        assert_eq!(too_high["error"], "denied:class_too_high");

        let r = ask(
            r#"{"tool":"brain.read","path":"10-Operations/p.md","class":"Internal","run_id":"r1"}"#,
        );
        assert_eq!(r["ok"], true);
        assert!(r["body"].as_str().unwrap().contains("Kaffee"));
        let high =
            ask(r#"{"tool":"brain.read","path":"03-Legal/v.md","class":"Internal","run_id":"r1"}"#);
        assert_eq!(high["error"], "denied:class_too_high");
        for bad in [
            "../secret.txt",
            "/etc/passwd",
            "10-Operations/../03-Legal/v.md",
            "nicht/da.md",
        ] {
            let r = ask(&format!(
                r#"{{"tool":"brain.read","path":"{bad}","class":"Internal","run_id":"r1"}}"#
            ));
            assert_eq!(r["ok"], false, "{bad}");
        }
        let bad_tool = ask(r#"{"tool":"brain.write","path":"x.md","class":"Internal"}"#);
        assert_eq!(bad_tool["error"], "denied:tool_not_allowed");

        let conn = rusqlite::Connection::open(&audit).unwrap();
        let all: String = conn
            .prepare("SELECT event_type || payload FROM audit")
            .unwrap()
            .query_map([], |r| r.get::<_, String>(0))
            .unwrap()
            .flatten()
            .collect();
        assert!(all.contains("broker_call"));
        assert!(
            !all.contains("Vergleichssumme")
                && !all.contains("03-Legal/v.md")
                && !all.contains("Kaffee")
        );
        verify_chain(&audit, &Ed25519Verifier::new(key.verifying_key())).unwrap();
    }
}

mod role_enforcement {
    use adc_core::audit::sign::{Ed25519Signer, Ed25519Verifier};
    use adc_core::audit::verify::verify_chain;
    use adc_core::audit::AuditLog;
    use adc_core::brain::index_vault;
    use adc_core::broker::Broker;
    use adc_core::roles::Roles;
    use adc_core::router::client::{ClientError, LlmClient};
    use ed25519_dalek::SigningKey;
    use std::fs;

    struct Embedder;
    impl LlmClient for Embedder {
        fn endpoint(&self) -> &str {
            "http://127.0.0.1:1"
        }
        fn generate(&self, _m: &str, _p: &str) -> Result<String, ClientError> {
            Err(ClientError("unused".into()))
        }
        fn embed(&self, _m: &str, input: &str) -> Result<Vec<f32>, ClientError> {
            let mut v = vec![0f32; 64];
            for w in input.to_lowercase().split(|c: char| !c.is_alphanumeric()) {
                if !w.is_empty() {
                    let h = w
                        .bytes()
                        .fold(7usize, |a, b| a.wrapping_mul(31).wrapping_add(b as usize));
                    v[h % 64] += 1.0;
                }
            }
            Ok(v)
        }
    }

    const ROLES: &str = r#"{"version":1,"roles":{
      "reader":{"clearance":"Internal","active":true,"tools":{"adc-db.vector_search":"read","obsidian.read_note":"read"}},
      "public_reader":{"clearance":"Public","active":true,"tools":{"brain.search":"read"}},
      "noreader":{"clearance":"Internal","active":true,"tools":{"list_issues":"read"}},
      "sleeper":{"clearance":"Internal","active":false,"tools":{"brain.search":"read"}}}}"#;

    #[test]
    fn roles_decide_who_may_call_which_tool_with_which_class() {
        let d = tempfile::tempdir().unwrap();
        let (vault, index, audit) = (
            d.path().join("v"),
            d.path().join("i.db"),
            d.path().join("a.db"),
        );
        fs::create_dir_all(vault.join("10-Operations")).unwrap();
        fs::write(
            vault.join("10-Operations/p.md"),
            "---\ndata_class: Internal\nowner: b\nsource: T\nupdated: 2026-11-21\n---\n# Kaffee\nDer Kaffee kommt montags.\n",
        )
        .unwrap();
        let mut seed = [0u8; 32];
        getrandom::fill(&mut seed).unwrap();
        let key = SigningKey::from_bytes(&seed);
        let (log, signer) = (
            AuditLog::open(&audit).unwrap(),
            Ed25519Signer::new(key.clone()),
        );
        index_vault(&vault, &index, &Embedder, "bge-m3", &log, &signer).unwrap();
        let cfg = format!(
            "{{\"brain\":{{\"index\":\"{}\",\"vault\":\"{}\",\"max_class\":\"Confidential\",\"model\":\"bge-m3\"}}}}",
            index.display(),
            vault.display()
        );
        let mut broker = Broker::from_json(&cfg, "{}").unwrap();
        broker.set_embedder(Box::new(Embedder));
        broker.set_roles(Roles::from_json(ROLES).unwrap());
        let ask = |r: &str| broker.handle(r, &log, &signer).unwrap();
        let err = |v: &serde_json::Value| v["error"].as_str().unwrap_or("").to_string();

        let ok = ask(
            r#"{"tool":"brain.search","query":"Kaffee","role":"reader","class":"Internal","run_id":"r1"}"#,
        );
        assert_eq!(ok["ok"], true, "{ok}");
        let read = ask(
            r#"{"tool":"brain.read","path":"10-Operations/p.md","role":"reader","class":"Internal"}"#,
        );
        assert_eq!(read["ok"], true, "{read}");

        let cases = [
            (
                r#"{"tool":"brain.search","query":"x","class":"Internal"}"#,
                "denied:role_missing",
            ),
            (
                r#"{"tool":"brain.search","query":"x","role":"ghost","class":"Internal"}"#,
                "denied:role_unknown",
            ),
            (
                r#"{"tool":"brain.search","query":"x","role":"sleeper","class":"Internal"}"#,
                "denied:role_inactive",
            ),
            (
                r#"{"tool":"brain.search","query":"x","role":"noreader","class":"Internal"}"#,
                "denied:tool_not_in_role",
            ),
            (
                r#"{"tool":"brain.read","path":"10-Operations/p.md","role":"public_reader","class":"Public"}"#,
                "denied:tool_not_in_role",
            ),
            (
                r#"{"tool":"brain.search","query":"x","role":"public_reader","class":"Internal"}"#,
                "denied:class_exceeds_role",
            ),
            (
                r#"{"tool":"brain.search","query":"x","role":"reader","class":"Confidential"}"#,
                "denied:class_exceeds_role",
            ),
        ];
        for (req, want) in cases {
            assert_eq!(err(&ask(req)), want, "{req}");
        }
        let all: String = rusqlite::Connection::open(&audit)
            .unwrap()
            .prepare("SELECT payload FROM audit WHERE event_type='broker_call'")
            .unwrap()
            .query_map([], |r| r.get::<_, String>(0))
            .unwrap()
            .flatten()
            .collect();
        assert!(all.contains("\"role\":\"reader\"") && all.contains("\"role\":\"ghost\""));
        verify_chain(&audit, &Ed25519Verifier::new(key.verifying_key())).unwrap();
    }

    #[test]
    fn without_roles_behaviour_is_unchanged() {
        let cfg =
            r#"{"brain":{"index":"/nonexistent","vault":"/nonexistent","max_class":"Internal"}}"#;
        let broker = Broker::from_json(cfg, "{}").unwrap();
        let d = tempfile::tempdir().unwrap();
        let log = AuditLog::open(&d.path().join("a.db")).unwrap();
        let mut seed = [0u8; 32];
        getrandom::fill(&mut seed).unwrap();
        let signer = Ed25519Signer::new(SigningKey::from_bytes(&seed));
        let r = broker
            .handle(
                r#"{"tool":"brain.read","path":"x.md","class":"Confidential"}"#,
                &log,
                &signer,
            )
            .unwrap();
        assert_eq!(
            r["error"], "denied:class_too_high",
            "ohne Rollen gilt nur die Konfigurationsgrenze"
        );
    }
}
