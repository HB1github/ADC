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
