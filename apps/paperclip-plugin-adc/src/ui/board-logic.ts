import type { Inbox, Verify } from "./index.js";

/** Spalten aus der Kette: offen = pending, freigabe/ablehnung = entschieden. Gesperrt ohne gueltige Kette. */
export function boardColumns(data: Pick<Inbox, "pending" | "decided"> & { verify?: Verify | null }) {
  const locked = !data.verify?.ok;
  const offen = data.pending;
  const freigabe = data.decided.filter((d) => d.status === "freigegeben");
  const ablehnung = data.decided.filter((d) => d.status === "abgelehnt");
  return { locked, offen, freigabe, ablehnung, counts: { offen: offen.length, freigabe: freigabe.length, ablehnung: ablehnung.length } };
}
