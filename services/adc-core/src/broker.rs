//! Credential-Broker (Prototyp, ADR-0024 §4, Iteration 4 WP5).
//!
//! Unix-Socket, Allowlist je Tool/Pfad, Credentials nur im Broker-Prozess (Store ausserhalb des Repos),
//! Datenklassen-Pruefung, Antwortfilter, Audit `broker_call` nur mit Hashes. Nur lesende GET-Aufrufe
//! gegen explizit konfigurierte Hosts (Prototyp: lokaler Mock-Dienst). Keine echten Dienste/Credentials.
use crate::audit::sign::AuditSigner;
use crate::audit::AuditLog;
use crate::router::classes::DataClass;
use crate::router::classify::classify_rules;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpStream, ToSocketAddrs};
use std::os::unix::net::{UnixListener, UnixStream};
use std::time::Duration;

const MAX_REQUEST: u64 = 64 * 1024;
const MAX_RESPONSE: u64 = 1024 * 1024;

pub struct ToolCfg {
    pub host: String,
    pub credential: String,
    pub paths: Vec<String>,
    pub max_class: DataClass,
}

pub struct Broker {
    tools: HashMap<String, ToolCfg>,
    creds: HashMap<String, String>,
}

impl Broker {
    /// `config`: {"tools": {"name": {"host": "127.0.0.1:9000", "credential": "key", "paths": ["/items"], "max_class": "Confidential"}}}
    /// `creds`: {"key": "geheimer-wert"}
    pub fn from_json(config: &str, creds: &str) -> Result<Self, String> {
        let c: Value = serde_json::from_str(config).map_err(|e| e.to_string())?;
        let cr: HashMap<String, String> = serde_json::from_str(creds).map_err(|e| e.to_string())?;
        let mut tools = HashMap::new();
        for (name, t) in c
            .get("tools")
            .and_then(Value::as_object)
            .ok_or("tools fehlt")?
        {
            let s = |k: &str| t.get(k).and_then(Value::as_str).map(str::to_string);
            tools.insert(
                name.clone(),
                ToolCfg {
                    host: s("host").ok_or("host fehlt")?,
                    credential: s("credential").ok_or("credential fehlt")?,
                    paths: t
                        .get("paths")
                        .and_then(Value::as_array)
                        .ok_or("paths fehlt")?
                        .iter()
                        .filter_map(|p| p.as_str().map(str::to_string))
                        .collect(),
                    max_class: s("max_class")
                        .and_then(|c| DataClass::parse(&c))
                        .ok_or("max_class fehlt/ungueltig")?,
                },
            );
        }
        Ok(Self { tools, creds: cr })
    }

    fn decide(&self, req: &Value) -> Result<(&ToolCfg, String), &'static str> {
        let tool = req
            .get("tool")
            .and_then(Value::as_str)
            .ok_or("missing_tool")?;
        let path = req
            .get("path")
            .and_then(Value::as_str)
            .ok_or("missing_path")?;
        let class = req
            .get("class")
            .and_then(Value::as_str)
            .and_then(DataClass::parse)
            .ok_or("missing_or_unknown_class")?;
        let cfg = self.tools.get(tool).ok_or("tool_not_allowed")?;
        if !cfg.paths.iter().any(|p| p == path) {
            return Err("path_not_allowed");
        }
        if class > cfg.max_class {
            return Err("class_too_high");
        }
        let cred = self
            .creds
            .get(&cfg.credential)
            .ok_or("credential_missing")?;
        Ok((cfg, cred.clone()))
    }

    fn fetch(cfg: &ToolCfg, path: &str, cred: &str) -> Result<(u16, String), String> {
        let addr = cfg
            .host
            .to_socket_addrs()
            .map_err(|e| e.to_string())?
            .next()
            .ok_or("unresolvable host")?;
        let mut s =
            TcpStream::connect_timeout(&addr, Duration::from_secs(5)).map_err(|e| e.to_string())?;
        s.set_read_timeout(Some(Duration::from_secs(10)))
            .map_err(|e| e.to_string())?;
        let req = format!(
            "GET {path} HTTP/1.0\r\nHost: {}\r\nAuthorization: Bearer {cred}\r\nConnection: close\r\n\r\n",
            cfg.host
        );
        s.write_all(req.as_bytes()).map_err(|e| e.to_string())?;
        let mut raw = Vec::new();
        s.take(MAX_RESPONSE)
            .read_to_end(&mut raw)
            .map_err(|e| e.to_string())?;
        let text = String::from_utf8_lossy(&raw).to_string();
        let status = text
            .split_whitespace()
            .nth(1)
            .and_then(|c| c.parse().ok())
            .unwrap_or(0);
        let body = text
            .split_once("\r\n\r\n")
            .map_or("", |(_, b)| b)
            .to_string();
        Ok((status, body))
    }

    /// Bearbeitet eine Anfrage (JSON) und liefert die Antwort (JSON); schreibt immer `broker_call`.
    pub fn handle(
        &self,
        line: &str,
        log: &AuditLog,
        signer: &dyn AuditSigner,
    ) -> Result<Value, rusqlite::Error> {
        let req: Value = serde_json::from_str(line).unwrap_or(Value::Null);
        let run_id = req.get("run_id").and_then(Value::as_str).unwrap_or("");
        let tool = req.get("tool").and_then(Value::as_str).unwrap_or("");
        let path = req.get("path").and_then(Value::as_str).unwrap_or("");
        let h = |s: &str| hex::encode(Sha256::digest(s.as_bytes()));
        let (resp, payload) = match self.decide(&req) {
            Err(reason) => (
                json!({"ok": false, "error": format!("denied:{reason}")}),
                json!({"run_id": run_id, "tool": tool, "path_sha256": h(path), "decision": "deny", "reason": reason}),
            ),
            Ok((cfg, cred)) => match Self::fetch(cfg, path, &cred) {
                Err(e) => (
                    json!({"ok": false, "error": "upstream_error"}),
                    json!({"run_id": run_id, "tool": tool, "path_sha256": h(path), "decision": "allow", "reason": "upstream_error", "error_sha256": h(&e)}),
                ),
                Ok((status, body)) => {
                    let mut out = body.replace(&cred, "[REDACTED]");
                    let mut filtered = out != body;
                    if classify_rules(&out).class == DataClass::Secret {
                        out = "[REDACTED: secret-like content]".to_string();
                        filtered = true;
                    }
                    (
                        json!({"ok": true, "status": status, "body": out, "filtered": filtered}),
                        json!({"run_id": run_id, "tool": tool, "path_sha256": h(path), "decision": "allow", "status": status, "resp_sha256": h(&out), "filtered": filtered}),
                    )
                }
            },
        };
        log.append(signer, "broker_call", "broker", &payload.to_string())?;
        Ok(resp)
    }

    fn serve_one(&self, mut s: UnixStream, log: &AuditLog, signer: &dyn AuditSigner) {
        let _ = s.set_read_timeout(Some(Duration::from_secs(10)));
        let mut line = String::new();
        let mut r = BufReader::new((&s).take(MAX_REQUEST));
        if r.read_line(&mut line).is_err() {
            return;
        }
        let resp = self
            .handle(&line, log, signer)
            .unwrap_or_else(|_| json!({"ok": false, "error": "audit_failed"}));
        let _ = writeln!(s, "{resp}");
    }

    /// Bedient `max` Verbindungen nacheinander (None = unbegrenzt).
    pub fn serve(
        &self,
        l: &UnixListener,
        log: &AuditLog,
        signer: &dyn AuditSigner,
        max: Option<usize>,
    ) {
        for (n, s) in l.incoming().flatten().enumerate() {
            self.serve_one(s, log, signer);
            if max.is_some_and(|m| n + 1 >= m) {
                break;
            }
        }
    }
}
