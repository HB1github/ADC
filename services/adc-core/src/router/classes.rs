/// Datenklassen (SECURITY/policy.example.yaml); Reihenfolge = aufsteigende Schutzstufe.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum DataClass {
    Public,
    Internal,
    Confidential,
    Restricted,
    Secret,
}

impl DataClass {
    pub fn parse(s: &str) -> Option<Self> {
        match s {
            "Public" => Some(Self::Public),
            "Internal" => Some(Self::Internal),
            "Confidential" => Some(Self::Confidential),
            "Restricted" => Some(Self::Restricted),
            "Secret" => Some(Self::Secret),
            _ => None,
        }
    }

    pub fn as_str(self) -> &'static str {
        match self {
            Self::Public => "Public",
            Self::Internal => "Internal",
            Self::Confidential => "Confidential",
            Self::Restricted => "Restricted",
            Self::Secret => "Secret",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Tier {
    T0,
    T1,
    T2,
}

impl Tier {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::T0 => "T0",
            Self::T1 => "T1",
            Self::T2 => "T2",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TierRule {
    Allow,
    Hitl,
    Deny,
}

/// Datenklasse x Tier gemaess policy.example.yaml; alles nicht Aufgefuehrte = Deny.
pub fn tier_rule(class: DataClass, tier: Tier) -> TierRule {
    match (class, tier) {
        (_, Tier::T0) => TierRule::Allow,
        (DataClass::Public, Tier::T1) => TierRule::Hitl,
        _ => TierRule::Deny,
    }
}

/// Erlaubte Modelle (OLLAMA_FREIGABEPLAN.md, ADR-0031 Option B: nur `gemma4:e4b`, `qwen3.5:4b`, `gemma4:12b`).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Purpose {
    Default,
    Fast,
    Embed,
}

impl Purpose {
    pub fn model(self) -> &'static str {
        match self {
            // Klassifizierer/Probes laufen mit dem Rollen-Standardmodell: kein Modellwechsel bei MAX_LOADED_MODELS=1.
            Self::Default => "gemma4:e4b",
            Self::Fast => "qwen3.5:4b",
            Self::Embed => "bge-m3",
        }
    }
}
