//! Second-Brain-Index (Iteration 5, ADR-0028): Obsidian-Vault -> Abschnitte -> Embeddings (lokal, `bge-m3`) in SQLite.
//! Nur Notizen mit gueltiger Datenklasse und ohne Secret werden indexiert; die Suche filtert nach der Klassengrenze des Aufrufers,
//! bevor gerankt wird. Audit (`brain_index`, `brain_search`) enthaelt nur Zaehler und Hashes.

use crate::audit::sign::AuditSigner;
use crate::audit::AuditLog;
use crate::router::classes::DataClass;
use crate::router::classify::{classify_rules, has_injection_marker};
use crate::router::client::LlmClient;
use rusqlite::{params, Connection};
use serde_json::json;
use sha2::{Digest, Sha256};
use std::collections::HashSet;
use std::path::Path;

const SKIP_DIRS: [&str; 4] = ["templates", ".obsidian", ".trash", "99-Archive"];
const MAX_CHUNK_CHARS: usize = 1500;

#[derive(Debug)]
pub struct BrainError(pub String);

impl<E: std::fmt::Display> From<E> for BrainError {
    fn from(e: E) -> Self {
        Self(e.to_string())
    }
}

#[derive(Debug, Default)]
pub struct IndexReport {
    pub indexed: usize,
    pub unchanged: usize,
    pub removed: usize,
    /// (Pfad, Grund): `frontmatter_missing`, `class_invalid`, `class_secret_forbidden`, `field_missing`, `secret_detected`.
    pub skipped: Vec<(String, String)>,
    /// Indexierte, aber auffaellige Notizen (Pfad, Marker): `injection_suspect` (Klasse wird auf Restricted angehoben).
    pub flagged: Vec<(String, String)>,
}

#[derive(Debug)]
pub struct Hit {
    pub path: String,
    pub heading: String,
    pub text: String,
    pub class: DataClass,
    pub score: f32,
}

fn hex_sha(s: &str) -> String {
    hex::encode(Sha256::digest(s.as_bytes()))
}

fn open_index(path: &Path) -> Result<Connection, BrainError> {
    let conn = Connection::open(path)?;
    // Geloeschte Inhalte werden mit Nullen ueberschrieben (DSGVO-Loeschkonzept), nicht nur ausgetragen.
    conn.execute_batch("PRAGMA secure_delete = ON;")?;
    conn.execute_batch(
        "CREATE TABLE IF NOT EXISTS notes (path TEXT PRIMARY KEY, sha TEXT NOT NULL, class TEXT NOT NULL);
         CREATE TABLE IF NOT EXISTS chunks (id INTEGER PRIMARY KEY, path TEXT NOT NULL, ord INTEGER NOT NULL,
            heading TEXT NOT NULL, text TEXT NOT NULL, class TEXT NOT NULL, class_rank INTEGER NOT NULL, emb BLOB NOT NULL);
         CREATE INDEX IF NOT EXISTS chunks_path ON chunks(path);
         CREATE TABLE IF NOT EXISTS report (id INTEGER PRIMARY KEY CHECK (id = 1), ts INTEGER NOT NULL, body TEXT NOT NULL);
         CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK (id = 1), model TEXT NOT NULL, dim INTEGER NOT NULL);",
    )?;
    Ok(conn)
}

fn read_meta(conn: &Connection) -> Option<(String, usize)> {
    conn.query_row("SELECT model, dim FROM meta WHERE id = 1", [], |r| {
        Ok((r.get::<_, String>(0)?, r.get::<_, i64>(1)? as usize))
    })
    .ok()
}

fn has_chunks(conn: &Connection) -> bool {
    conn.query_row("SELECT 1 FROM chunks LIMIT 1", [], |_| Ok(()))
        .is_ok()
}

/// Modell, mit dem der Index gebaut wurde (`None`: leer oder Altindex ohne Metadaten).
pub fn index_model(index: &Path) -> Option<String> {
    if !index.exists() {
        return None;
    }
    read_meta(&open_index(index).ok()?).map(|m| m.0)
}

struct Note<'a> {
    class: DataClass,
    body: &'a str,
}

/// Frontmatter pruefen; Fehlergrund als Skip-Code.
fn parse_note(text: &str) -> Result<Note<'_>, &'static str> {
    let rest = text.strip_prefix("---\n").ok_or("frontmatter_missing")?;
    let end = rest.find("\n---\n").ok_or("frontmatter_missing")?;
    let (head, body) = (&rest[..end], &rest[end + 5..]);
    let field = |k: &str| {
        head.lines()
            .find_map(|l| l.strip_prefix(k)?.strip_prefix(':'))
            .map(|v| v.split('#').next().unwrap_or("").trim())
            .filter(|v| !v.is_empty() && !v.starts_with('<'))
    };
    let class = match field("data_class") {
        Some("Secret") => return Err("class_secret_forbidden"),
        Some(c) => DataClass::parse(c).ok_or("class_invalid")?,
        None => return Err("class_invalid"),
    };
    if ["owner", "source", "updated"]
        .iter()
        .any(|k| field(k).is_none())
    {
        return Err("field_missing");
    }
    if classify_rules(body).class == DataClass::Secret {
        return Err("secret_detected");
    }
    Ok(Note { class, body })
}

/// Abschnitte nach Markdown-Ueberschriften, lange Abschnitte werden an Absaetzen geteilt.
fn chunks(body: &str) -> Vec<(String, String)> {
    let mut out: Vec<(String, String)> = vec![];
    let (mut heading, mut buf) = (String::new(), String::new());
    let mut flush = |heading: &str, buf: &mut String| {
        let t = buf.trim();
        if !t.is_empty() {
            let mut cur = String::new();
            for para in t.split("\n\n") {
                if !cur.is_empty() && cur.len() + para.len() > MAX_CHUNK_CHARS {
                    out.push((heading.to_string(), std::mem::take(&mut cur)));
                }
                if !cur.is_empty() {
                    cur.push_str("\n\n");
                }
                cur.push_str(para);
            }
            if !cur.is_empty() {
                out.push((heading.to_string(), cur));
            }
        }
        buf.clear();
    };
    for line in body.lines() {
        if line.starts_with('#') {
            flush(&heading, &mut buf);
            heading = line.trim_start_matches('#').trim().to_string();
        }
        buf.push_str(line);
        buf.push('\n');
    }
    flush(&heading, &mut buf);
    out
}

fn collect(root: &Path, dir: &Path, out: &mut Vec<(String, String)>) -> Result<(), BrainError> {
    let mut entries: Vec<_> = std::fs::read_dir(dir)?.collect::<Result<_, _>>()?;
    entries.sort_by_key(|e| e.file_name());
    for e in entries {
        let p = e.path();
        let name = e.file_name().to_string_lossy().to_string();
        if p.is_dir() {
            if !SKIP_DIRS.contains(&name.as_str()) {
                collect(root, &p, out)?;
            }
        } else if name.ends_with(".md") {
            let rel = p.strip_prefix(root)?.to_string_lossy().replace('\\', "/");
            if rel != "README.md" {
                out.push((rel, std::fs::read_to_string(&p)?));
            }
        }
    }
    Ok(())
}

fn blob(v: &[f32]) -> Vec<u8> {
    v.iter().flat_map(|x| x.to_le_bytes()).collect()
}

fn unblob(b: &[u8]) -> Vec<f32> {
    b.chunks_exact(4)
        .map(|c| f32::from_le_bytes([c[0], c[1], c[2], c[3]]))
        .collect()
}

pub fn index_vault(
    vault: &Path,
    index: &Path,
    client: &dyn LlmClient,
    model: &str,
    log: &AuditLog,
    signer: &dyn AuditSigner,
) -> Result<IndexReport, BrainError> {
    let conn = open_index(index)?;
    let mut meta = read_meta(&conn);
    match &meta {
        Some((m, _)) if m != model => {
            return Err(BrainError(format!(
                "index_model_mismatch: Index nutzt '{m}', angefragt '{model}'; Neuaufbau noetig (--rebuild)"
            )))
        }
        None if has_chunks(&conn) => {
            return Err(BrainError(
                "index_no_metadata: Altindex ohne Modellangabe; Neuaufbau noetig (--rebuild)".into(),
            ))
        }
        _ => {}
    }
    let mut files = vec![];
    collect(vault, vault, &mut files)?;
    let mut rep = IndexReport::default();
    let mut seen: HashSet<String> = HashSet::new();
    for (rel, text) in &files {
        seen.insert(rel.clone());
        let sha = hex_sha(text);
        let known: Option<String> = conn
            .query_row("SELECT sha FROM notes WHERE path = ?1", [rel], |r| r.get(0))
            .ok();
        if known.as_deref() == Some(sha.as_str()) {
            rep.unchanged += 1;
            continue;
        }
        let tx = conn.unchecked_transaction()?;
        tx.execute("DELETE FROM chunks WHERE path = ?1", [rel])?;
        tx.execute("DELETE FROM notes WHERE path = ?1", [rel])?;
        match parse_note(text) {
            Err(why) => rep.skipped.push((rel.clone(), why.to_string())),
            Ok(note) => {
                let class = note.class.max(classify_rules(note.body).class);
                if has_injection_marker(note.body) {
                    rep.flagged
                        .push((rel.clone(), "injection_suspect".to_string()));
                }
                for (i, (heading, chunk)) in chunks(note.body).into_iter().enumerate() {
                    let emb = client
                        .embed(model, &chunk)
                        .map_err(|e| BrainError(format!("embed: {e:?}")))?;
                    match meta.as_ref().map(|m| m.1) {
                        Some(d) if d != emb.len() => {
                            return Err(BrainError(format!(
                                "index_dim_mismatch: Index {d}, Embedding {}",
                                emb.len()
                            )))
                        }
                        Some(_) => {}
                        None => {
                            tx.execute(
                                "INSERT INTO meta (id, model, dim) VALUES (1, ?1, ?2)",
                                params![model, emb.len() as i64],
                            )?;
                            meta = Some((model.to_string(), emb.len()));
                        }
                    }
                    tx.execute(
                        "INSERT INTO chunks (path, ord, heading, text, class, class_rank, emb) VALUES (?1,?2,?3,?4,?5,?6,?7)",
                        params![rel, i as i64, heading, chunk, class.as_str(), class as i64, blob(&emb)],
                    )?;
                }
                tx.execute(
                    "INSERT INTO notes (path, sha, class) VALUES (?1,?2,?3)",
                    params![rel, sha, class.as_str()],
                )?;
                rep.indexed += 1;
            }
        }
        tx.commit()?;
    }
    let stale: Vec<String> = conn
        .prepare("SELECT path FROM notes")?
        .query_map([], |r| r.get::<_, String>(0))?
        .collect::<Result<_, _>>()?;
    for path in stale.iter().filter(|p| !seen.contains(*p)) {
        conn.execute("DELETE FROM chunks WHERE path = ?1", [path])?;
        conn.execute("DELETE FROM notes WHERE path = ?1", [path])?;
        rep.removed += 1;
    }
    let mut names: Vec<&String> = seen.iter().collect();
    names.sort();
    let payload = json!({
        "indexed": rep.indexed, "unchanged": rep.unchanged, "skipped": rep.skipped.len(), "removed": rep.removed,
        "flagged": rep.flagged.len(),
        "vault_sha256": hex_sha(&names.iter().map(|s| s.as_str()).collect::<Vec<_>>().join("\n")),
    });
    let ts = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_or(0, |d| d.as_secs() as i64);
    let body = json!({"indexed": rep.indexed, "unchanged": rep.unchanged, "removed": rep.removed,
        "skipped": rep.skipped.iter().map(|(p, w)| json!({"path": p, "reason": w})).collect::<Vec<_>>(),
        "flagged": rep.flagged.iter().map(|(p, w)| json!({"path": p, "flag": w})).collect::<Vec<_>>()});
    conn.execute(
        "INSERT OR REPLACE INTO report (id, ts, body) VALUES (1, ?1, ?2)",
        params![ts, body.to_string()],
    )?;
    log.append(signer, "brain_index", "brain", &payload.to_string())?;
    Ok(rep)
}

fn cosine(a: &[f32], b: &[f32]) -> f32 {
    let dot: f32 = a.iter().zip(b).map(|(x, y)| x * y).sum();
    let na: f32 = a.iter().map(|x| x * x).sum::<f32>().sqrt();
    let nb: f32 = b.iter().map(|x| x * x).sum::<f32>().sqrt();
    if na == 0.0 || nb == 0.0 {
        0.0
    } else {
        dot / (na * nb)
    }
}

/// Baut den Index komplett neu (auch mit anderem Modell) in eine Nachbardatei und ersetzt den alten erst nach Erfolg
/// per Umbenennung (gleiches Dateisystem). Bei Fehler bleibt der bisherige Index unveraendert. Zugriffe waehrend des
/// Austauschs sind vom Betreiber zu pausieren.
pub fn rebuild_vault(
    vault: &Path,
    index: &Path,
    client: &dyn LlmClient,
    model: &str,
    log: &AuditLog,
    signer: &dyn AuditSigner,
) -> Result<IndexReport, BrainError> {
    let mut name = index.as_os_str().to_owned();
    name.push(".new");
    let tmp = std::path::PathBuf::from(name);
    let _ = std::fs::remove_file(&tmp);
    let built = index_vault(vault, &tmp, client, model, log, signer).and_then(|rep| {
        let conn = open_index(&tmp)?;
        if has_chunks(&conn) && read_meta(&conn).is_none() {
            return Err(BrainError(
                "index_no_metadata: Neuaufbau unvollstaendig".into(),
            ));
        }
        Ok(rep)
    });
    match built {
        Ok(rep) => {
            std::fs::rename(&tmp, index)?;
            Ok(rep)
        }
        Err(e) => {
            let _ = std::fs::remove_file(&tmp);
            Err(e)
        }
    }
}

/// Aehnlichkeitssuche; Treffer hoeherer Klasse als `max_class` werden nie geladen.
#[allow(clippy::too_many_arguments)]
pub fn search(
    index: &Path,
    client: &dyn LlmClient,
    expected_model: Option<&str>,
    query: &str,
    max_class: DataClass,
    k: usize,
    log: &AuditLog,
    signer: &dyn AuditSigner,
) -> Result<Vec<Hit>, BrainError> {
    let conn = open_index(index)?;
    let (model, dim) = match read_meta(&conn) {
        Some(m) => m,
        None if has_chunks(&conn) => {
            return Err(BrainError(
                "index_no_metadata: Altindex ohne Modellangabe; Neuaufbau noetig".into(),
            ))
        }
        None => (
            expected_model
                .ok_or_else(|| {
                    BrainError("index_no_model: Index leer, kein Modell angegeben".into())
                })?
                .to_string(),
            0,
        ),
    };
    if let Some(e) = expected_model.filter(|e| *e != model) {
        return Err(BrainError(format!(
            "index_model_mismatch: Index nutzt '{model}', angefragt '{e}'"
        )));
    }
    let q = client
        .embed(&model, query)
        .map_err(|e| BrainError(format!("embed: {e:?}")))?;
    if dim != 0 && q.len() != dim {
        return Err(BrainError(format!(
            "index_dim_mismatch: Index {dim}, Anfrage {}",
            q.len()
        )));
    }
    let mut stmt =
        conn.prepare("SELECT path, heading, text, class, emb FROM chunks WHERE class_rank <= ?1")?;
    let mut hits: Vec<Hit> = stmt
        .query_map([max_class as i64], |r| {
            Ok((
                r.get::<_, String>(0)?,
                r.get::<_, String>(1)?,
                r.get::<_, String>(2)?,
                r.get::<_, String>(3)?,
                r.get::<_, Vec<u8>>(4)?,
            ))
        })?
        .filter_map(Result::ok)
        .filter_map(|(path, heading, text, class, emb)| {
            let v = unblob(&emb);
            (v.len() == q.len()).then(|| Hit {
                score: cosine(&q, &v),
                class: DataClass::parse(&class).unwrap_or(DataClass::Restricted),
                path,
                heading,
                text,
            })
        })
        .collect();
    hits.sort_by(|a, b| b.score.total_cmp(&a.score));
    hits.truncate(k);
    let top = hits.iter().map(|h| h.class).max().map(DataClass::as_str);
    let payload = json!({
        "query_sha256": hex_sha(query), "max_class": max_class.as_str(), "k": k, "hits": hits.len(), "max_hit_class": top,
        "hit_paths_sha256": hits.iter().map(|h| hex_sha(&h.path)[..12].to_string()).collect::<Vec<_>>(),
    });
    log.append(signer, "brain_search", "brain", &payload.to_string())?;
    Ok(hits)
}

/// Liest eine indexierte Notiz (Klasse aus dem Index, nicht aus der Datei); Fehler = Ablehnungsgrund.
pub fn read_note(
    index: &Path,
    vault: &Path,
    rel: &str,
    max_class: DataClass,
) -> Result<(DataClass, String), &'static str> {
    let p = Path::new(rel);
    if rel.is_empty()
        || p.is_absolute()
        || p.components()
            .any(|c| !matches!(c, std::path::Component::Normal(_)))
    {
        return Err("path_invalid");
    }
    let conn = open_index(index).map_err(|_| "index_unavailable")?;
    let (class, sha): (String, String) = conn
        .query_row("SELECT class, sha FROM notes WHERE path = ?1", [rel], |r| {
            Ok((r.get(0)?, r.get(1)?))
        })
        .map_err(|_| "not_indexed")?;
    let class = DataClass::parse(&class).unwrap_or(DataClass::Restricted);
    if class > max_class {
        return Err("class_too_high");
    }
    let text = std::fs::read_to_string(vault.join(p)).map_err(|_| "not_indexed")?;
    if hex_sha(&text) != sha {
        return Err("index_stale");
    }
    Ok((class, text))
}

/// Sofortige Loeschung einer Notiz aus dem Index (Betroffenenanfrage); die Notiz muss danach auch im Vault entfernt werden,
/// sonst wird sie beim naechsten Index-Lauf wieder aufgenommen. Audit `brain_forget` nur mit Hash.
pub fn forget(
    index: &Path,
    rel: &str,
    log: &AuditLog,
    signer: &dyn AuditSigner,
) -> Result<usize, BrainError> {
    let conn = open_index(index)?;
    let n = conn.execute("DELETE FROM chunks WHERE path = ?1", [rel])?;
    conn.execute("DELETE FROM notes WHERE path = ?1", [rel])?;
    let payload = json!({"path_sha256": hex_sha(rel), "chunks_removed": n});
    log.append(signer, "brain_forget", "brain", &payload.to_string())?;
    Ok(n)
}

/// Nur lesender Zustand des Index fuer die UI: Zaehler, Klassenverteilung, letzter Lauf (Pfade, keine Inhalte).
pub fn status(index: &Path) -> Result<serde_json::Value, BrainError> {
    let conn = Connection::open_with_flags(index, rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY)?;
    let count = |sql: &str| conn.query_row(sql, [], |r| r.get::<_, i64>(0));
    let mut by_class = serde_json::Map::new();
    let mut stmt = conn.prepare("SELECT class, COUNT(*) FROM notes GROUP BY class")?;
    for row in stmt.query_map([], |r| Ok((r.get::<_, String>(0)?, r.get::<_, i64>(1)?)))? {
        let (c, n) = row?;
        by_class.insert(c, json!(n));
    }
    let last: Option<(i64, String)> = conn
        .query_row("SELECT ts, body FROM report WHERE id = 1", [], |r| {
            Ok((r.get(0)?, r.get(1)?))
        })
        .ok();
    Ok(json!({
        "notes": count("SELECT COUNT(*) FROM notes")?, "chunks": count("SELECT COUNT(*) FROM chunks")?,
        "by_class": by_class,
        "last_run": last.map(|(ts, b)| json!({"ts": ts, "report": serde_json::from_str::<serde_json::Value>(&b).unwrap_or(json!(null))})),
    }))
}
