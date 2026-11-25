/** Menschenrollen (Iteration 6): viewer (nur lesen), operator (vorsichtige Aktionen), admin (alles inkl. Freigaben). */
export type HumanRole = "viewer" | "operator" | "admin";
export type Action = "pause" | "deny" | "kill-switch" | "approve" | "resume" | "passkey" | "chat" | "voice";
export type RoleCfg = { allowedUserIds?: string; operatorUserIds?: string };

/** Mindestrolle je Aktion: risikosenkende Aktionen (Pausieren, Ablehnen, Kill-Switch) ab operator, risikoerhoehende (Freigeben, Fortsetzen, Passkey) nur admin. */
export const NEEDS: Record<Action, HumanRole> = { pause: "operator", deny: "operator", "kill-switch": "operator", approve: "admin", resume: "admin", passkey: "admin", chat: "viewer", voice: "viewer" };
const RANK: Record<HumanRole, number> = { viewer: 0, operator: 1, admin: 2 };
export const ids = (s?: string) => (s ?? "").split(",").map((x) => x.trim()).filter(Boolean);

/** `allowedUserIds` sind die Admins (bisheriges Verhalten), `operatorUserIds` die Operatoren, alle anderen angemeldeten Nutzer sind viewer. */
export function roleOf(cfg: RoleCfg, userId: string | null | undefined): HumanRole {
  if (!userId) return "viewer";
  if (ids(cfg.allowedUserIds).includes(userId)) return "admin";
  if (ids(cfg.operatorUserIds).includes(userId)) return "operator";
  return "viewer";
}

export const can = (role: HumanRole, action: Action) => RANK[role] >= RANK[NEEDS[action]];

/** Fuer die UI (nur Anzeige; erzwungen wird in jeder Aktion serverseitig). */
export const capabilities = (role: HumanRole) => ({
  role,
  pause: can(role, "pause"), deny: can(role, "deny"), killSwitch: can(role, "kill-switch"),
  approve: can(role, "approve"), resume: can(role, "resume"), passkey: can(role, "passkey"),
});
export type Caps = ReturnType<typeof capabilities>;

/** Ablehnungsgrund der Aktion fuer diesen Nutzer (null = erlaubt). Ohne konfigurierte Admins bleibt alles gesperrt (sicherer Standard). */
export function denyReason(cfg: RoleCfg, actor: { type: string; userId: string | null }, action: Action): string | null {
  if (actor.type !== "user" || !actor.userId) return "not_a_board_user";
  if (!ids(cfg.allowedUserIds).length) return "allowedUserIds_not_configured";
  const role = roleOf(cfg, actor.userId);
  if (can(role, action)) return null;
  return role === "viewer" ? "user_not_allowed" : "role_insufficient";
}
