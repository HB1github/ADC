//! Agentenrollen zur Laufzeit (Iteration 6): liest `AGENTS/roles.json` (erzeugt aus den Rollen-YAMLs) und stellt Freigabestufe,
//! erlaubte Tools und Aktivstatus bereit. Der Broker erzwingt sie; Aufrufer koennen ihre Freigabe nicht selbst festlegen.

use crate::router::classes::DataClass;
use serde_json::Value;
use std::collections::HashMap;

#[derive(Debug, Clone)]
pub struct Role {
    pub clearance: DataClass,
    pub active: bool,
    pub tools: HashMap<String, String>,
}

#[derive(Debug, Clone, Default)]
pub struct Roles(HashMap<String, Role>);

/// Broker-Tool -> Rollen-Tool-Namen (eigener oder in den Rollen-YAMLs benutzter Name genuegt).
pub fn tool_aliases(tool: &str) -> Vec<&str> {
    match tool {
        "brain.search" => vec!["brain.search", "adc-db.vector_search"],
        "brain.read" => vec!["brain.read", "obsidian.read_note"],
        other => vec![other],
    }
}

impl Roles {
    pub fn from_json(s: &str) -> Result<Self, String> {
        let v: Value = serde_json::from_str(s).map_err(|e| e.to_string())?;
        let roles = v
            .get("roles")
            .and_then(Value::as_object)
            .ok_or("roles fehlt")?;
        let mut out = HashMap::new();
        for (id, r) in roles {
            let clearance = r
                .get("clearance")
                .and_then(Value::as_str)
                .and_then(DataClass::parse)
                .ok_or_else(|| format!("{id}: clearance fehlt/ungueltig"))?;
            let tools = r
                .get("tools")
                .and_then(Value::as_object)
                .ok_or_else(|| format!("{id}: tools fehlt"))?
                .iter()
                .map(|(k, a)| (k.clone(), a.as_str().unwrap_or("read").to_string()))
                .collect();
            out.insert(
                id.clone(),
                Role {
                    clearance,
                    active: r.get("active").and_then(Value::as_bool).unwrap_or(false),
                    tools,
                },
            );
        }
        Ok(Self(out))
    }

    pub fn get(&self, id: &str) -> Option<&Role> {
        self.0.get(id)
    }

    /// Darf die Rolle dieses Tool nutzen? Ablehnungsgrund oder die Freigabestufe der Rolle.
    pub fn check(&self, role_id: Option<&str>, tool: &str) -> Result<DataClass, &'static str> {
        let id = role_id.filter(|r| !r.is_empty()).ok_or("role_missing")?;
        let role = self.get(id).ok_or("role_unknown")?;
        if !role.active {
            return Err("role_inactive");
        }
        if !tool_aliases(tool)
            .iter()
            .any(|t| role.tools.contains_key(*t))
        {
            return Err("tool_not_in_role");
        }
        Ok(role.clearance)
    }
}
