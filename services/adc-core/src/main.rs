use adc_core::audit::anchor::{make_anchor, verify_anchors, AnchorError};
use adc_core::audit::sign::Ed25519Verifier;
use adc_core::audit::verify::{verify_chain, VerifyError};
use std::path::PathBuf;
use std::process::ExitCode;

use adc_core::audit::sign::Ed25519Signer;
use adc_core::audit::AuditLog;
use adc_core::hitl::passkey::{authorize_passkey, Approvers, PasskeyAssertion};
use adc_core::hitl::request::{file_request, NewRequest};
use adc_core::hitl::token::ApprovalToken;
use adc_core::hitl::verify::verify_approvals;
use adc_core::hitl::{authorize, ApprovalPolicy, ApprovalRequest, HitlError};
use ed25519_dalek::{SigningKey, VerifyingKey};
use std::io::Read;

const USAGE: &str = "usage:
  adc-core verify --db <audit.db> (--pubkey <hex> | --pubkey-file <path>) [--anchors <anchors.jsonl> [--anchor-pubkey <hex> | --anchor-pubkey-file <path>]]
  adc-core anchor --db <audit.db> --key-file <seed-hex> --out <anchors.jsonl>   (haengt signierten Checkpoint an)
  adc-core audit-append --db <audit.db> --audit-key-file <seed-hex> --event-type <t> --actor <a> --payload <json>
  adc-core classify --db <audit.db> --audit-key-file <seed-hex> --actor <a> [--run-id <id>] [--ollama <url>] [--no-model]   (Text auf stdin, JSON-Ergebnis auf stdout, Audit classify_decision)
  adc-core classify-rules   (Text auf stdin, nur deterministische Regeln, JSON {'class','reason'}, kein Modell, kein Audit)
  adc-core brain-index --vault <ordner> --index <index.db> --db <audit.db> --audit-key-file <seed-hex> [--model bge-m3] [--rebuild] [--ollama <url>]   (Second-Brain-Vault indexieren; Modell/Dimension stehen im Index, --rebuild baut neu und tauscht atomar, Audit brain_index)
  adc-core brain-search --index <index.db> --db <audit.db> --audit-key-file <seed-hex> --query <text> [--max-class Internal] [--k 5] [--model <erwartet>] [--ollama <url>]   (Suche (Modell kommt aus dem Index), Klassenfilter, Audit brain_search)
  adc-core brain-forget --index <index.db> --db <audit.db> --audit-key-file <seed-hex> --path <relativer-notizpfad>   (Notiz sofort aus dem Index loeschen, Audit brain_forget; Notiz danach auch im Vault entfernen)
  adc-core brain-status --index <index.db>   (nur lesend: Zaehler, Klassenverteilung, letzter Index-Lauf als JSON)
  adc-core audit-export --db <audit.db> (--pubkey <hex> | --pubkey-file <p>) [--anchors <jsonl>] [--limit <n>] [--event-prefix <p>]   (--limit -1 = alle, --event-prefix filtert vor dem Limit; nur lesend: JSON mit verify-Status und letzten Eintraegen)
  adc-core broker --socket <path> --config <tools.json> --creds <creds.json> --db <audit.db> --audit-key-file <seed-hex> [--max-requests <n>]   (Credential-Broker-Prototyp, Unix-Socket)
  adc-core hitl-request --db <audit.db> --audit-key-file <seed-hex> --id <request-id> --author <agent> --action <text> --class <Klasse> --tier <T0|T1|T2> --policy <text> [--context-sha256 <h>] [--risk high|medium|low]   (Freigabe-Anfrage in die Kette; gibt id + diff_hash als JSON aus)
  adc-core pubkey --key-stdin   (Public Key als Hex zum Seed auf stdin)
  adc-core sign-approval --issue <id> --diff-hash <h> --approver <id> --ttl-secs <n> --key-stdin   (Seed als Hex auf stdin)
  adc-core approve --db <audit.db> --audit-key-file <seed-hex> (--approver-pubkey <hex> | --approver-pubkey-file <p>)
                   [--approver-id hakan] --issue <id> --diff-hash <h> (--token-stdin | --token-file <p>)   (Anfrage und Autor kommen aus der Kette)
  adc-core approve-passkey --db <audit.db> --audit-key-file <seed-hex> --approvers <approvers.json> --issue <id> --diff-hash <h>   (Assertion als JSON auf stdin)
  adc-core verify-approvals --db <audit.db> (--pubkey <hex> | --pubkey-file <p>) --approvers <approvers.json> --from <seq>   (nur lesend: prueft Kette und jede Freigabe ab <seq>; JSON, Exit 1 bei Verstoss)";

fn arg(args: &[String], name: &str) -> Option<String> {
    args.iter()
        .position(|a| a == name)
        .and_then(|i| args.get(i + 1))
        .cloned()
}

fn verify(args: &[String]) -> ExitCode {
    let (Some(db), pk) = (arg(args, "--db"), arg(args, "--pubkey")) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let pk =
        pk.or_else(|| arg(args, "--pubkey-file").and_then(|p| std::fs::read_to_string(p).ok()));
    let Some(verifier) = pk.as_deref().and_then(Ed25519Verifier::from_hex) else {
        eprintln!("invalid or missing public key\n{USAGE}");
        return ExitCode::from(2);
    };
    let db = PathBuf::from(db);
    match verify_chain(&db, &verifier) {
        Ok(n) => {
            if let Some(a) = arg(args, "--anchors") {
                // Anker koennen mit einem eigenen Schluessel signiert sein (Hakan, H6); Standard: Schluessel der Kette.
                let apk = arg(args, "--anchor-pubkey").or_else(|| {
                    arg(args, "--anchor-pubkey-file").and_then(|p| std::fs::read_to_string(p).ok())
                });
                let anchor_verifier = match apk {
                    Some(h) => match Ed25519Verifier::from_hex(&h) {
                        Some(v) => v,
                        None => {
                            eprintln!("invalid anchor public key");
                            return ExitCode::from(2);
                        }
                    },
                    None => verifier,
                };
                match verify_anchors(&db, &PathBuf::from(a), &anchor_verifier) {
                    Ok(k) => println!("OK: {n} entries verified, {k} anchors verified"),
                    Err(AnchorError::Io(e)) => {
                        eprintln!("ERROR: {e}");
                        return ExitCode::from(2);
                    }
                    Err(e) => {
                        eprintln!("TAMPERED: {e}");
                        return ExitCode::from(1);
                    }
                }
            } else {
                println!("OK: {n} entries verified");
            }
            ExitCode::SUCCESS
        }
        Err(VerifyError::Db(e)) => {
            eprintln!("ERROR: {e}");
            ExitCode::from(2)
        }
        Err(e) => {
            eprintln!("TAMPERED: {e}");
            ExitCode::from(1)
        }
    }
}

fn anchor(args: &[String]) -> ExitCode {
    let key = arg(args, "--key-file")
        .and_then(|p| std::fs::read_to_string(p).ok())
        .and_then(|s| seed_key(&s));
    let (Some(db), Some(key), Some(out)) = (arg(args, "--db"), key, arg(args, "--out")) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let ts = now_secs() as i64 * 1000;
    let line = match make_anchor(&PathBuf::from(db), &Ed25519Signer::new(key), ts) {
        Ok(l) => l,
        Err(e) => {
            eprintln!("ERROR: {e}");
            return ExitCode::from(2);
        }
    };
    let res = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(&out)
        .and_then(|mut f| std::io::Write::write_all(&mut f, format!("{line}\n").as_bytes()));
    match res {
        Ok(()) => {
            println!("{line}");
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("ERROR: {e}");
            ExitCode::from(2)
        }
    }
}

fn seed_key(hex_seed: &str) -> Option<SigningKey> {
    let seed: [u8; 32] = hex::decode(hex_seed.trim()).ok()?.try_into().ok()?;
    Some(SigningKey::from_bytes(&seed))
}

fn read_stdin() -> String {
    let mut s = String::new();
    let _ = std::io::stdin().read_to_string(&mut s);
    s
}

fn audit_key(args: &[String]) -> Option<SigningKey> {
    seed_key(&std::fs::read_to_string(arg(args, "--audit-key-file")?).ok()?)
}

fn classify_rules_cmd() -> ExitCode {
    use adc_core::router::classify::classify_rules;
    let hit = classify_rules(&read_stdin());
    println!(
        "{}",
        serde_json::json!({"class": hit.class.as_str(), "reason": hit.reason})
    );
    ExitCode::SUCCESS
}

fn classify_cmd(args: &[String]) -> ExitCode {
    use adc_core::router::classify::classify_run;
    use adc_core::router::client::{LlmClient, OllamaClient};
    let (Some(db), Some(key), Some(actor)) =
        (arg(args, "--db"), audit_key(args), arg(args, "--actor"))
    else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let text = read_stdin();
    let url = arg(args, "--ollama").unwrap_or_else(|| "http://10.0.2.100:11434".into());
    let client = OllamaClient::new(&url, std::time::Duration::from_secs(120));
    let model: Option<&dyn LlmClient> = if args.iter().any(|a| a == "--no-model") {
        None
    } else {
        Some(&client)
    };
    let run_id = arg(args, "--run-id");
    let res = AuditLog::open(&PathBuf::from(db))
        .map_err(|e| e.to_string())
        .and_then(|log| {
            classify_run(
                &log,
                &Ed25519Signer::new(key),
                model,
                &actor,
                &text,
                run_id.as_deref(),
            )
            .map_err(|e| format!("{e:?}"))
        });
    match res {
        Ok(c) => {
            println!(
                "{}",
                serde_json::json!({"class": c.class.as_str(), "tier": "T0", "reason": c.reason})
            );
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("ERROR: {e}");
            ExitCode::from(2)
        }
    }
}

fn audit_export(args: &[String]) -> ExitCode {
    let Some(db) = arg(args, "--db") else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let pk = arg(args, "--pubkey")
        .or_else(|| arg(args, "--pubkey-file").and_then(|p| std::fs::read_to_string(p).ok()));
    let Some(verifier) = pk.as_deref().and_then(Ed25519Verifier::from_hex) else {
        eprintln!("invalid or missing public key\n{USAGE}");
        return ExitCode::from(2);
    };
    let limit: i64 = arg(args, "--limit")
        .and_then(|l| l.parse().ok())
        .unwrap_or(200);
    let prefix = arg(args, "--event-prefix").unwrap_or_default();
    let dbp = PathBuf::from(&db);
    let (ok, entries, anchors, error) = match verify_chain(&dbp, &verifier) {
        Ok(n) => match arg(args, "--anchors") {
            Some(a) => match verify_anchors(&dbp, &PathBuf::from(a), &verifier) {
                Ok(k) => (true, n, Some(k), None),
                Err(e) => (false, n, None, Some(e.to_string())),
            },
            None => (true, n, None, None),
        },
        Err(e) => (false, 0, None, Some(e.to_string())),
    };
    let conn = match rusqlite::Connection::open_with_flags(
        &dbp,
        rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY,
    ) {
        Ok(c) => c,
        Err(e) => {
            eprintln!("ERROR: {e}");
            return ExitCode::from(2);
        }
    };
    let mut events = Vec::new();
    // Waehrend der Pruefung angehaengte Eintraege sind ungeprueft und bleiben aussen vor
    // (die Kette waechst nur, `entries` ist zugleich die letzte gepruefte Nummer).
    let verified_up_to = if ok { entries as i64 } else { i64::MAX };
    if let Ok(mut st) = conn.prepare(
        "SELECT seq, ts, event_type, actor, payload, hash FROM audit WHERE seq <= ?2 AND substr(event_type, 1, length(?3)) = ?3 ORDER BY seq DESC LIMIT ?1",
    ) {
        if let Ok(rows) = st.query_map(rusqlite::params![limit, verified_up_to, prefix], |r| {
            let payload: String = r.get(4)?;
            Ok(serde_json::json!({
                "seq": r.get::<_, i64>(0)?, "ts": r.get::<_, i64>(1)?,
                "event_type": r.get::<_, String>(2)?, "actor": r.get::<_, String>(3)?,
                "payload": serde_json::from_str::<serde_json::Value>(&payload).unwrap_or(serde_json::Value::String(payload)),
                "hash": r.get::<_, String>(5)?,
            }))
        }) {
            events.extend(rows.flatten());
        }
    }
    println!(
        "{}",
        serde_json::json!({
            "verify": {"ok": ok, "entries": entries, "anchors": anchors, "error": error},
            "events": events,
        })
    );
    ExitCode::SUCCESS
}

fn broker_cmd(args: &[String]) -> ExitCode {
    use adc_core::broker::Broker;
    use std::os::unix::fs::PermissionsExt;
    let (Some(sock), Some(cfg), Some(creds), Some(db), Some(key)) = (
        arg(args, "--socket"),
        arg(args, "--config"),
        arg(args, "--creds"),
        arg(args, "--db"),
        audit_key(args),
    ) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let read = |p: &str| std::fs::read_to_string(p);
    let (Ok(cfg), Ok(creds)) = (read(&cfg), read(&creds)) else {
        eprintln!("ERROR: config/creds nicht lesbar");
        return ExitCode::from(2);
    };
    let broker = match Broker::from_json(&cfg, &creds) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("ERROR: {e}");
            return ExitCode::from(2);
        }
    };
    let log = match AuditLog::open(&PathBuf::from(db)) {
        Ok(l) => l,
        Err(e) => {
            eprintln!("ERROR: {e}");
            return ExitCode::from(2);
        }
    };
    let _ = std::fs::remove_file(&sock);
    let listener = match std::os::unix::net::UnixListener::bind(&sock) {
        Ok(l) => l,
        Err(e) => {
            eprintln!("ERROR: {e}");
            return ExitCode::from(2);
        }
    };
    let _ = std::fs::set_permissions(&sock, std::fs::Permissions::from_mode(0o600));
    let max = arg(args, "--max-requests").and_then(|n| n.parse().ok());
    broker.serve(&listener, &log, &Ed25519Signer::new(key), max);
    ExitCode::SUCCESS
}

fn hitl_request(args: &[String]) -> ExitCode {
    let (
        Some(db),
        Some(key),
        Some(id),
        Some(author),
        Some(action),
        Some(class),
        Some(tier),
        Some(policy),
    ) = (
        arg(args, "--db"),
        audit_key(args),
        arg(args, "--id"),
        arg(args, "--author"),
        arg(args, "--action"),
        arg(args, "--class"),
        arg(args, "--tier"),
        arg(args, "--policy"),
    )
    else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let risk = arg(args, "--risk").unwrap_or_else(|| "medium".into());
    let context = arg(args, "--context-sha256").unwrap_or_default();
    let request = NewRequest {
        id: &id,
        author: &author,
        action: &action,
        class: &class,
        tier: &tier,
        policy: &policy,
        risk: &risk,
        context_sha256: &context,
    };
    let log = match AuditLog::open(&PathBuf::from(db)) {
        Ok(l) => l,
        Err(e) => {
            eprintln!("ERROR: {e}");
            return ExitCode::from(2);
        }
    };
    match file_request(&log, &Ed25519Signer::new(key), &request) {
        Ok(diff_hash) => {
            println!(
                "{}",
                serde_json::json!({"issue_id": id, "diff_hash": diff_hash})
            );
            ExitCode::SUCCESS
        }
        Err(HitlError::Rejected(r)) => {
            eprintln!("REJECTED: {r}");
            ExitCode::from(1)
        }
        Err(HitlError::Db(e)) => {
            eprintln!("ERROR: {e}");
            ExitCode::from(2)
        }
    }
}

fn audit_append(args: &[String]) -> ExitCode {
    let (Some(db), Some(key), Some(ev), Some(actor), Some(payload)) = (
        arg(args, "--db"),
        audit_key(args),
        arg(args, "--event-type"),
        arg(args, "--actor"),
        arg(args, "--payload"),
    ) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    // Freigabe und Anfrage schreiben nur die Befehle, die sie pruefen (ADR-0035).
    if ["hitl_approved", "hitl_request"].contains(&ev.as_str()) {
        eprintln!("REJECTED: reserved_event_type");
        return ExitCode::from(1);
    }
    match AuditLog::open(&PathBuf::from(db))
        .and_then(|l| l.append(&Ed25519Signer::new(key), &ev, &actor, &payload))
    {
        Ok(seq) => {
            println!("{seq}");
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("ERROR: {e}");
            ExitCode::from(2)
        }
    }
}

fn now_secs() -> u64 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
}

fn pubkey() -> ExitCode {
    let Some(key) = seed_key(&read_stdin()) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    println!("{}", hex::encode(key.verifying_key().to_bytes()));
    ExitCode::SUCCESS
}

fn sign_approval(args: &[String]) -> ExitCode {
    let ttl = arg(args, "--ttl-secs").and_then(|t| t.parse::<u64>().ok());
    let key = args
        .iter()
        .any(|a| a == "--key-stdin")
        .then(|| seed_key(&read_stdin()))
        .flatten();
    let (Some(issue), Some(hash), Some(approver), Some(ttl), Some(key)) = (
        arg(args, "--issue"),
        arg(args, "--diff-hash"),
        arg(args, "--approver"),
        ttl,
        key,
    ) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let mut nonce = [0u8; 16];
    if std::fs::File::open("/dev/urandom")
        .and_then(|mut f| f.read_exact(&mut nonce))
        .is_err()
    {
        eprintln!("ERROR: no randomness");
        return ExitCode::from(2);
    }
    let t = ApprovalToken::sign(
        &Ed25519Signer::new(key),
        &issue,
        &hash,
        &approver,
        &hex::encode(nonce),
        now_secs() + ttl,
    );
    println!("{}", t.to_json());
    ExitCode::SUCCESS
}

fn report_decision(issue: &str, result: Result<(), HitlError>) -> ExitCode {
    match result {
        Ok(()) => {
            println!("APPROVED: {issue}");
            ExitCode::SUCCESS
        }
        Err(HitlError::Rejected(r)) => {
            eprintln!("REJECTED: {r}");
            ExitCode::from(1)
        }
        Err(HitlError::Db(e)) => {
            eprintln!("ERROR: {e}");
            ExitCode::from(2)
        }
    }
}

fn load_approvers(args: &[String]) -> Option<Approvers> {
    let path = arg(args, "--approvers")?;
    Approvers::from_json(&std::fs::read_to_string(path).ok()?)
}

fn verify_approvals_cmd(args: &[String]) -> ExitCode {
    let pk = arg(args, "--pubkey")
        .or_else(|| arg(args, "--pubkey-file").and_then(|p| std::fs::read_to_string(p).ok()))
        .and_then(|h| {
            let b: [u8; 32] = hex::decode(h.trim()).ok()?.try_into().ok()?;
            VerifyingKey::from_bytes(&b).ok()
        });
    let from = arg(args, "--from").and_then(|f| f.parse::<i64>().ok());
    let (Some(db), Some(pk), Some(approvers), Some(from)) =
        (arg(args, "--db"), pk, load_approvers(args), from)
    else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let result = verify_approvals(&PathBuf::from(db), &pk, &approvers, from);
    println!("{result}");
    ExitCode::from(u8::from(result["ok"] != true))
}

fn approve_passkey(args: &[String]) -> ExitCode {
    let approvers = load_approvers(args);
    let (Some(db), Some(key), Some(approvers), Some(issue), Some(hash)) = (
        arg(args, "--db"),
        audit_key(args),
        approvers,
        arg(args, "--issue"),
        arg(args, "--diff-hash"),
    ) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let Some(assertion) = PasskeyAssertion::from_json(&read_stdin()) else {
        eprintln!("ERROR: malformed_assertion");
        return ExitCode::from(2);
    };
    let Ok(log) = AuditLog::open(&PathBuf::from(db)) else {
        eprintln!("ERROR: cannot open audit db");
        return ExitCode::from(2);
    };
    let req = ApprovalRequest {
        issue_id: &issue,
        diff_hash: &hash,
    };
    let signer = Ed25519Signer::new(key);
    let result = authorize_passkey(&log, &signer, &approvers, &req, &assertion, now_secs());
    report_decision(&issue, result)
}

fn approve(args: &[String]) -> ExitCode {
    let pk = arg(args, "--approver-pubkey").or_else(|| {
        arg(args, "--approver-pubkey-file").and_then(|p| std::fs::read_to_string(p).ok())
    });
    let approver_key = pk.and_then(|h| {
        let b: [u8; 32] = hex::decode(h.trim()).ok()?.try_into().ok()?;
        VerifyingKey::from_bytes(&b).ok()
    });
    let token_src = if args.iter().any(|a| a == "--token-stdin") {
        Some(read_stdin())
    } else {
        arg(args, "--token-file").and_then(|p| std::fs::read_to_string(p).ok())
    };
    let (Some(db), Some(key), Some(approver_key), Some(issue), Some(hash), Some(src)) = (
        arg(args, "--db"),
        audit_key(args),
        approver_key,
        arg(args, "--issue"),
        arg(args, "--diff-hash"),
        token_src,
    ) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let db = PathBuf::from(db);
    let Ok(log) = AuditLog::open(&db) else {
        eprintln!("ERROR: cannot open audit db");
        return ExitCode::from(2);
    };
    let Some(token) = ApprovalToken::from_json(&src) else {
        eprintln!("REJECTED: malformed_token");
        return ExitCode::from(1);
    };
    let agents = [key.verifying_key()];
    let approver_id = arg(args, "--approver-id").unwrap_or_else(|| "hakan".into());
    let policy = ApprovalPolicy {
        approver_id: &approver_id,
        approver_key: &approver_key,
        agent_keys: &agents,
    };
    let req = ApprovalRequest {
        issue_id: &issue,
        diff_hash: &hash,
    };
    let result = authorize(
        &log,
        &Ed25519Signer::new(key),
        &policy,
        &req,
        &token,
        now_secs(),
    );
    report_decision(&issue, result)
}

fn brain_client(args: &[String]) -> adc_core::router::client::OllamaClient {
    let url = arg(args, "--ollama").unwrap_or_else(|| "http://10.0.2.100:11434".into());
    adc_core::router::client::OllamaClient::new(&url, std::time::Duration::from_secs(120))
}

fn brain_index_cmd(args: &[String]) -> ExitCode {
    let (Some(vault), Some(index), Some(db), Some(key)) = (
        arg(args, "--vault"),
        arg(args, "--index"),
        arg(args, "--db"),
        audit_key(args),
    ) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let model = arg(args, "--model")
        .or_else(|| adc_core::brain::index_model(std::path::Path::new(&index)))
        .unwrap_or_else(|| "bge-m3".into());
    let run = if args.iter().any(|a| a == "--rebuild") {
        adc_core::brain::rebuild_vault
    } else {
        adc_core::brain::index_vault
    };
    let res = AuditLog::open(&PathBuf::from(db))
        .map_err(|e| e.to_string())
        .and_then(|log| {
            run(
                std::path::Path::new(&vault),
                std::path::Path::new(&index),
                &brain_client(args),
                &model,
                &log,
                &Ed25519Signer::new(key),
            )
            .map_err(|e| e.0)
        });
    match res {
        Ok(r) => {
            let skipped: Vec<_> = r
                .skipped
                .iter()
                .map(|(p, why)| serde_json::json!({"path": p, "reason": why}))
                .collect();
            let flagged: Vec<_> = r
                .flagged
                .iter()
                .map(|(p, why)| serde_json::json!({"path": p, "flag": why}))
                .collect();
            println!(
                "{}",
                serde_json::json!({"indexed": r.indexed, "unchanged": r.unchanged, "removed": r.removed, "skipped": skipped, "flagged": flagged})
            );
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("ERROR: {e}");
            ExitCode::from(2)
        }
    }
}

fn brain_search_cmd(args: &[String]) -> ExitCode {
    use adc_core::router::classes::DataClass;
    let (Some(index), Some(db), Some(key), Some(query)) = (
        arg(args, "--index"),
        arg(args, "--db"),
        audit_key(args),
        arg(args, "--query"),
    ) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let Some(max_class) =
        DataClass::parse(&arg(args, "--max-class").unwrap_or_else(|| "Internal".into()))
    else {
        eprintln!("ERROR: invalid --max-class");
        return ExitCode::from(2);
    };
    let k = arg(args, "--k").and_then(|v| v.parse().ok()).unwrap_or(5);
    let model = arg(args, "--model");
    let res = AuditLog::open(&PathBuf::from(db))
        .map_err(|e| e.to_string())
        .and_then(|log| {
            adc_core::brain::search(
                std::path::Path::new(&index),
                &brain_client(args),
                model.as_deref(),
                &query,
                max_class,
                k,
                &log,
                &Ed25519Signer::new(key),
            )
            .map_err(|e| e.0)
        });
    match res {
        Ok(hits) => {
            let out: Vec<_> = hits
                .iter()
                .map(|h| serde_json::json!({"path": h.path, "heading": h.heading, "class": h.class.as_str(), "score": h.score, "text": h.text}))
                .collect();
            println!("{}", serde_json::json!({"hits": out}));
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("ERROR: {e}");
            ExitCode::from(2)
        }
    }
}

fn brain_forget_cmd(args: &[String]) -> ExitCode {
    let (Some(index), Some(db), Some(key), Some(path)) = (
        arg(args, "--index"),
        arg(args, "--db"),
        audit_key(args),
        arg(args, "--path"),
    ) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let res = AuditLog::open(&PathBuf::from(db))
        .map_err(|e| e.to_string())
        .and_then(|log| {
            adc_core::brain::forget(
                std::path::Path::new(&index),
                &path,
                &log,
                &Ed25519Signer::new(key),
            )
            .map_err(|e| e.0)
        });
    match res {
        Ok(n) => {
            println!("{}", serde_json::json!({"chunks_removed": n}));
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("ERROR: {e}");
            ExitCode::from(2)
        }
    }
}

fn brain_status_cmd(args: &[String]) -> ExitCode {
    let Some(index) = arg(args, "--index") else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    match adc_core::brain::status(std::path::Path::new(&index)) {
        Ok(v) => {
            println!("{v}");
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("ERROR: {}", e.0);
            ExitCode::from(2)
        }
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.first().map(String::as_str) {
        Some("verify") => verify(&args),
        Some("anchor") => anchor(&args),
        Some("audit-append") => audit_append(&args),
        Some("classify") => classify_cmd(&args),
        Some("classify-rules") => classify_rules_cmd(),
        Some("brain-index") => brain_index_cmd(&args),
        Some("brain-search") => brain_search_cmd(&args),
        Some("brain-forget") => brain_forget_cmd(&args),
        Some("brain-status") => brain_status_cmd(&args),
        Some("broker") => broker_cmd(&args),
        Some("hitl-request") => hitl_request(&args),
        Some("audit-export") => audit_export(&args),
        Some("pubkey") => pubkey(),
        Some("sign-approval") => sign_approval(&args),
        Some("approve") => approve(&args),
        Some("approve-passkey") => approve_passkey(&args),
        Some("verify-approvals") => verify_approvals_cmd(&args),
        _ => {
            eprintln!("{USAGE}");
            ExitCode::from(2)
        }
    }
}
