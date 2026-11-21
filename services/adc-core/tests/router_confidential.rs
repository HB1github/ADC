use adc_core::audit::sign::{Ed25519Signer, Ed25519Verifier};
use adc_core::audit::verify::verify_chain;
use adc_core::audit::AuditLog;
use adc_core::router::classes::{DataClass, Purpose, Tier};
use adc_core::router::client::{ClientError, LlmClient, OllamaClient};
use adc_core::router::{Decision, RouteRequest, Router, RouterError, HOST_OLLAMA};
use ed25519_dalek::SigningKey;
use std::cell::Cell;
use std::time::Duration;

struct Mock {
    endpoint: &'static str,
    calls: Cell<u32>,
}

impl Mock {
    fn new(endpoint: &'static str) -> Self {
        Self {
            endpoint,
            calls: Cell::new(0),
        }
    }
}

impl LlmClient for Mock {
    fn endpoint(&self) -> &str {
        self.endpoint
    }
    fn generate(&self, _: &str, _: &str) -> Result<String, ClientError> {
        self.calls.set(self.calls.get() + 1);
        Ok("ok".into())
    }
    fn embed(&self, _: &str, _: &str) -> Result<Vec<f32>, ClientError> {
        self.calls.set(self.calls.get() + 1);
        Ok(vec![0.0])
    }
}

struct Fx {
    _d: tempfile::TempDir,
    path: std::path::PathBuf,
    log: AuditLog,
    signer: Ed25519Signer,
    verifier: Ed25519Verifier,
}

fn fx() -> Fx {
    let d = tempfile::tempdir().unwrap();
    let path = d.path().join("audit.db");
    let mut seed = [0u8; 32];
    getrandom::fill(&mut seed).unwrap();
    let key = SigningKey::from_bytes(&seed);
    Fx {
        log: AuditLog::open(&path).unwrap(),
        signer: Ed25519Signer::new(key.clone()),
        verifier: Ed25519Verifier::new(key.verifying_key()),
        path,
        _d: d,
    }
}

fn req<'a>(declared: Option<&'a str>, floor: Option<&'a str>, tier: Tier) -> RouteRequest<'a> {
    RouteRequest {
        actor: "agent:research",
        declared_class: declared,
        floor_class: floor,
        requested_tier: tier,
        purpose: Purpose::Default,
    }
}

fn denied(r: Result<String, RouterError>) -> &'static str {
    match r {
        Err(RouterError::Denied(why)) => why,
        other => panic!("expected denial, got {other:?}"),
    }
}

#[test]
fn confidential_never_reaches_tier1_or_tier2() {
    let r = Router::default();
    for class in ["Confidential", "Restricted", "Secret"] {
        for tier in [Tier::T1, Tier::T2] {
            let d = r.route(&req(Some(class), None, tier));
            assert_eq!(
                d,
                Decision::Deny {
                    reason: "class_forbids_tier"
                },
                "{class} {tier:?}"
            );
            let f = fx();
            let m = Mock::new(HOST_OLLAMA);
            denied(r.generate(&f.log, &f.signer, &m, &req(Some(class), None, tier), "x"));
            assert_eq!(m.calls.get(), 0);
        }
    }
}

#[test]
fn local_classes_route_to_tier0_default_model() {
    let r = Router::default();
    for (s, c) in [
        ("Public", DataClass::Public),
        ("Internal", DataClass::Internal),
        ("Confidential", DataClass::Confidential),
        ("Restricted", DataClass::Restricted),
        ("Secret", DataClass::Secret),
    ] {
        assert_eq!(
            r.route(&req(Some(s), None, Tier::T0)),
            Decision::Allow {
                tier: Tier::T0,
                model: "qwen3.5:9b",
                class: c
            }
        );
    }
}

#[test]
fn misclassification_floor_wins() {
    let r = Router::default();
    let d = r.route(&req(Some("Public"), Some("Confidential"), Tier::T1));
    assert_eq!(
        d,
        Decision::Deny {
            reason: "class_forbids_tier"
        }
    );
    let d = r.route(&req(Some("Public"), Some("Confidential"), Tier::T0));
    assert!(matches!(
        d,
        Decision::Allow {
            class: DataClass::Confidential,
            ..
        }
    ));
}

#[test]
fn unknown_or_missing_class_is_blocked() {
    let r = Router::default();
    for (d, f, why) in [
        (None, None, "missing_class"),
        (Some("public"), None, "unknown_class"),
        (Some(""), None, "unknown_class"),
        (Some("Public"), Some("TopSecret"), "unknown_class"),
    ] {
        assert_eq!(
            r.route(&req(d, f, Tier::T0)),
            Decision::Deny { reason: why }
        );
    }
}

#[test]
fn external_tiers_inactive_in_mvp() {
    let r = Router::default();
    assert_eq!(
        r.route(&req(Some("Public"), None, Tier::T1)),
        Decision::Deny {
            reason: "hitl_required"
        }
    );
    assert_eq!(
        r.route(&req(Some("Public"), None, Tier::T2)),
        Decision::Deny {
            reason: "class_forbids_tier"
        }
    );
    let f = fx();
    let m = Mock::new(HOST_OLLAMA);
    denied(r.generate(
        &f.log,
        &f.signer,
        &m,
        &req(Some("Public"), None, Tier::T1),
        "x",
    ));
    assert_eq!(m.calls.get(), 0);
}

#[test]
fn endpoint_outside_allowlist_is_blocked_and_audited() {
    let r = Router::default();
    let f = fx();
    for ep in [
        "http://127.0.0.1:11434",
        "https://openrouter.ai",
        "http://10.0.2.100:11434@evil.example",
        "http://10.0.2.100:11435",
    ] {
        let m = Mock::new(ep);
        let why = denied(r.generate(
            &f.log,
            &f.signer,
            &m,
            &req(Some("Public"), None, Tier::T0),
            "x",
        ));
        assert_eq!(why, "endpoint_not_allowlisted");
        assert_eq!(m.calls.get(), 0);
    }
    assert_eq!(verify_chain(&f.path, &f.verifier).unwrap(), 4);
}

#[test]
fn every_decision_and_call_is_audited_and_signed() {
    let r = Router::default();
    let f = fx();
    let m = Mock::new(HOST_OLLAMA);
    r.generate(
        &f.log,
        &f.signer,
        &m,
        &req(Some("Confidential"), None, Tier::T0),
        "geheim",
    )
    .unwrap();
    denied(r.generate(
        &f.log,
        &f.signer,
        &m,
        &req(Some("Confidential"), None, Tier::T1),
        "x",
    ));
    let mut e = req(Some("Internal"), None, Tier::T0);
    e.purpose = Purpose::Embed;
    r.embed(&f.log, &f.signer, &m, &e, "x").unwrap();
    // decision+call, decision(deny), decision+call
    assert_eq!(verify_chain(&f.path, &f.verifier).unwrap(), 5);
    let c = rusqlite::Connection::open(&f.path).unwrap();
    let types: Vec<String> = c
        .prepare("SELECT event_type FROM audit ORDER BY seq")
        .unwrap()
        .query_map([], |r| r.get(0))
        .unwrap()
        .map(Result::unwrap)
        .collect();
    assert_eq!(
        types,
        [
            "route_decision",
            "model_call",
            "route_decision",
            "route_decision",
            "model_call"
        ]
    );
    let payloads: String = c
        .query_row("SELECT group_concat(payload) FROM audit", [], |r| r.get(0))
        .unwrap();
    assert!(
        !payloads.contains("geheim"),
        "Prompt darf nicht im Audit stehen"
    );
}

#[test]
fn purpose_maps_to_approved_models_only() {
    let r = Router::default();
    for (p, model) in [
        (Purpose::Default, "qwen3.5:9b"),
        (Purpose::Fast, "qwen3.5:4b"),
        (Purpose::Embed, "bge-m3"),
    ] {
        let mut q = req(Some("Public"), None, Tier::T0);
        q.purpose = p;
        assert!(matches!(r.route(&q), Decision::Allow { model: m, .. } if m == model));
    }
}

/// Echter Aufruf gegen das Host-Ollama aus der VM; Dummy-Inhalt.
/// Ausfuehren: cargo test --test router_confidential -- --ignored --nocapture
#[test]
#[ignore]
fn live_host_ollama_from_vm() {
    let r = Router::default();
    let f = fx();
    let c = OllamaClient::new(HOST_OLLAMA, Duration::from_secs(120));
    let mut q = req(Some("Public"), None, Tier::T0);
    q.purpose = Purpose::Fast;
    let out = r
        .generate(&f.log, &f.signer, &c, &q, "Antworte mit einem Wort: Hallo")
        .unwrap();
    println!("LIVE generate qwen3.5:4b -> {out:?}");
    assert!(!out.trim().is_empty());
    q.purpose = Purpose::Embed;
    let v = r.embed(&f.log, &f.signer, &c, &q, "Hallo Welt").unwrap();
    println!("LIVE embed bge-m3 -> {} dims", v.len());
    assert_eq!(v.len(), 1024);
    assert_eq!(verify_chain(&f.path, &f.verifier).unwrap(), 4);
}
