pub mod classes;
pub mod classify;
pub mod client;

use crate::audit::sign::AuditSigner;
use crate::audit::AuditLog;
use classes::{tier_rule, DataClass, Purpose, Tier, TierRule};
use client::{ClientError, LlmClient};
use serde_json::json;
use sha2::{Digest, Sha256};
use std::time::Instant;

/// Einziger erlaubter Endpoint im MVP: Host-Ollama aus der VM (QEMU-User-Netz).
pub const HOST_OLLAMA: &str = "http://10.0.2.100:11434";

/// Tier 1/2 sind im MVP nicht aktiv (ROADMAP §2, kein Tier-2-Cloud-Modell).
const EXTERNAL_TIERS_ACTIVE: bool = false;

pub struct RouteRequest<'a> {
    pub actor: &'a str,
    /// Vom Aufrufer deklarierte Datenklasse; fehlend/unbekannt = Blockade.
    pub declared_class: Option<&'a str>,
    /// Mindestklasse aus Quelle/Rolle; hoeher als deklariert = Fehlklassifizierung, es gilt die hoehere.
    pub floor_class: Option<&'a str>,
    pub requested_tier: Tier,
    pub purpose: Purpose,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Decision {
    Allow {
        tier: Tier,
        model: &'static str,
        class: DataClass,
    },
    Deny {
        reason: &'static str,
    },
}

#[derive(Debug)]
pub enum RouterError {
    Denied(&'static str),
    Audit(rusqlite::Error),
    Client(ClientError),
}

struct Call<'a> {
    model: &'a str,
    input: &'a str,
    endpoint: &'a str,
    started: Instant,
}

pub struct Router {
    allowlist: Vec<String>,
}

impl Default for Router {
    fn default() -> Self {
        Self::new(vec![HOST_OLLAMA.to_string()])
    }
}

fn parse_opt(s: Option<&str>) -> Result<Option<DataClass>, ()> {
    s.map(|v| DataClass::parse(v).ok_or(())).transpose()
}

impl Router {
    pub fn new(allowlist: Vec<String>) -> Self {
        Self { allowlist }
    }

    /// Reine Routing-Entscheidung, fail-closed.
    pub fn route(&self, req: &RouteRequest) -> Decision {
        let deny = |reason| Decision::Deny { reason };
        let Ok(declared) = parse_opt(req.declared_class) else {
            return deny("unknown_class");
        };
        let Ok(floor) = parse_opt(req.floor_class) else {
            return deny("unknown_class");
        };
        let Some(class) = declared.max(floor) else {
            return deny("missing_class");
        };
        match tier_rule(class, req.requested_tier) {
            TierRule::Deny => return deny("class_forbids_tier"),
            TierRule::Hitl => return deny("hitl_required"),
            TierRule::Allow => {}
        }
        if req.requested_tier != Tier::T0 && !EXTERNAL_TIERS_ACTIVE {
            return deny("tier_inactive_mvp");
        }
        Decision::Allow {
            tier: Tier::T0,
            model: req.purpose.model(),
            class,
        }
    }

    fn authorize(
        &self,
        log: &AuditLog,
        signer: &dyn AuditSigner,
        client: &dyn LlmClient,
        req: &RouteRequest,
    ) -> Result<&'static str, RouterError> {
        let mut decision = self.route(req);
        if matches!(decision, Decision::Allow { .. })
            && !self.allowlist.iter().any(|a| a == client.endpoint())
        {
            decision = Decision::Deny {
                reason: "endpoint_not_allowlisted",
            };
        }
        let payload = match &decision {
            Decision::Allow { tier, model, class } => json!({
                "decision": "allow", "class": class.as_str(), "tier": tier.as_str(),
                "model": model, "endpoint": client.endpoint(),
                "declared": req.declared_class, "floor": req.floor_class,
            }),
            Decision::Deny { reason } => json!({
                "decision": "deny", "reason": reason, "tier": req.requested_tier.as_str(),
                "endpoint": client.endpoint(),
                "declared": req.declared_class, "floor": req.floor_class,
            }),
        };
        log.append(signer, "route_decision", req.actor, &payload.to_string())
            .map_err(RouterError::Audit)?;
        match decision {
            Decision::Allow { model, .. } => Ok(model),
            Decision::Deny { reason } => Err(RouterError::Denied(reason)),
        }
    }

    fn audit_call(
        &self,
        log: &AuditLog,
        signer: &dyn AuditSigner,
        req: &RouteRequest,
        call: &Call,
        result: &Result<usize, ClientError>,
    ) -> Result<(), RouterError> {
        let payload = json!({
            "model": call.model, "endpoint": call.endpoint,
            "input_sha256": hex::encode(Sha256::digest(call.input.as_bytes())),
            "input_bytes": call.input.len(),
            "ok": result.is_ok(),
            "output_len": result.as_ref().ok(),
            "error": result.as_ref().err().map(|e| e.to_string()),
            "ms": call.started.elapsed().as_millis() as u64,
        });
        log.append(signer, "model_call", req.actor, &payload.to_string())
            .map(|_| ())
            .map_err(RouterError::Audit)
    }

    pub fn generate(
        &self,
        log: &AuditLog,
        signer: &dyn AuditSigner,
        client: &dyn LlmClient,
        req: &RouteRequest,
        prompt: &str,
    ) -> Result<String, RouterError> {
        if req.purpose == Purpose::Embed {
            return Err(RouterError::Denied("wrong_purpose"));
        }
        let model = self.authorize(log, signer, client, req)?;
        let started = Instant::now();
        let out = client.generate(model, prompt);
        let n = out.as_ref().map(|s| s.len()).map_err(|e| e.clone());
        let call = Call {
            model,
            input: prompt,
            endpoint: client.endpoint(),
            started,
        };
        self.audit_call(log, signer, req, &call, &n)?;
        out.map_err(RouterError::Client)
    }

    pub fn embed(
        &self,
        log: &AuditLog,
        signer: &dyn AuditSigner,
        client: &dyn LlmClient,
        req: &RouteRequest,
        input: &str,
    ) -> Result<Vec<f32>, RouterError> {
        if req.purpose != Purpose::Embed {
            return Err(RouterError::Denied("wrong_purpose"));
        }
        let model = self.authorize(log, signer, client, req)?;
        let started = Instant::now();
        let out = client.embed(model, input);
        let n = out.as_ref().map(|v| v.len()).map_err(|e| e.clone());
        let call = Call {
            model,
            input,
            endpoint: client.endpoint(),
            started,
        };
        self.audit_call(log, signer, req, &call, &n)?;
        out.map_err(RouterError::Client)
    }
    /// Klassifiziert den tatsaechlichen Eingabetext (`classify`, T0) und routet mit dem Maximum aus
    /// Aufrufer-Floor und Klassifizierung. Klassifizierungsfehler heben auf mindestens Restricted;
    /// Secret im Text wird nie an ein Modell gesendet (`blocked_secret`, enforce).
    fn floor_for(
        &self,
        log: &AuditLog,
        signer: &dyn AuditSigner,
        client: &dyn LlmClient,
        req: &RouteRequest,
        text: &str,
    ) -> Result<&'static str, RouterError> {
        let given =
            parse_opt(req.floor_class).map_err(|()| RouterError::Denied("unknown_class"))?;
        let c = classify::classify(log, signer, Some(client), req.actor, text)?;
        if c.class == DataClass::Secret {
            return Err(RouterError::Denied("blocked_secret"));
        }
        Ok(given.map_or(c.class, |g| g.max(c.class)).as_str())
    }

    pub fn generate_classified(
        &self,
        log: &AuditLog,
        signer: &dyn AuditSigner,
        client: &dyn LlmClient,
        req: &RouteRequest,
        prompt: &str,
    ) -> Result<String, RouterError> {
        let floor = self.floor_for(log, signer, client, req, prompt)?;
        let req = RouteRequest {
            actor: req.actor,
            declared_class: req.declared_class,
            floor_class: Some(floor),
            requested_tier: req.requested_tier,
            purpose: req.purpose,
        };
        self.generate(log, signer, client, &req, prompt)
    }

    pub fn embed_classified(
        &self,
        log: &AuditLog,
        signer: &dyn AuditSigner,
        client: &dyn LlmClient,
        req: &RouteRequest,
        input: &str,
    ) -> Result<Vec<f32>, RouterError> {
        let floor = self.floor_for(log, signer, client, req, input)?;
        let req = RouteRequest {
            actor: req.actor,
            declared_class: req.declared_class,
            floor_class: Some(floor),
            requested_tier: req.requested_tier,
            purpose: req.purpose,
        };
        self.embed(log, signer, client, &req, input)
    }
}
