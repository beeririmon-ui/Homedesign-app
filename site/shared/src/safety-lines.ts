/**
 * S13: the "תקנים ובטיחות" row's Hebrew lines, zod-free, so the product page loads them without the schemas of
 * ./safety (which re-exports this). Never a claim the card does not make.
 */
import type { PublicSafety, TOY_STANDARDS } from './safety';

const STANDARD_HE: Record<(typeof TOY_STANDARDS)[number], string> = { EN71: 'EN 71', 'SI-562': 'ת"י 562', EN13613: 'EN 13613' };

/** IP code → whether it is splash-proof (second digit ≥ 4: IP44, IPX4, IP65…), the bathroom requirement (ד.5). */
function splashProof(ip: string): boolean {
  const m = /^IP([0-9X])([0-9X])$/.exec(ip);
  return !!m && m[2] !== 'X' && Number(m[2]) >= 4;
}

/** MOCK56 (Q54-12): the plug in Hebrew; a kind not known here is not said ("IL type H (SKU chosen); …" → "ישראלי") */
const PLUG_HE: Record<string, string> = { EU: 'אירופי', IL: 'ישראלי' };
const plugHe = (raw: string | null | undefined): string | null => PLUG_HE[/^[A-Z]{2}\b/.exec(raw ?? '')?.[0] ?? ''] ?? null;
/** the voltage alone, without the listing's English around it ("AC85-265V (listing: …)" → "85-265V") */
const voltageHe = (raw: string): string => {
  const m = /^(?:AC|DC)?\s*(\d+(?:\s*[-–]\s*\d+)?)\s*V/i.exec(raw);
  return m ? `${m[1]}V` : raw;
};

/** FB172 (the owner, 2027-01-01): a lamp that needs a converter its supplier does not ship says so on its page */
export const CONVERTER_HE = 'נדרש ממיר מתח, אינו כלול';

export type SafetyLine = { text: string; href?: string };

/** The Hebrew lines of the row, in a fixed order. Never a claim the card does not make. */
export function safetyLinesHe(s: PublicSafety | null | undefined): SafetyLine[] {
  if (!s) return [];
  const lines: SafetyLine[] = [];
  // FB163: nothing verified on a toy or a lamp: that first, and for a lamp the seller's CE as the seller's. A toy's page
  // never carries a standard's name without its document
  const isCe = (name: string) => /^CE\b/i.test(name);
  if (s.undeclared) {
    lines.push({ text: 'אין תקינה מוצהרת' });
    if (s.undeclared === 'lamp' && (s.ce === true || s.certificates.some((c) => isCe(c.name)))) lines.push({ text: 'המוכר כותב CE, אין מסמך' });
  }
  const certificates = s.undeclared === 'toy' ? [] : s.certificates.filter((c) => !s.undeclared || !isCe(c.name));
  const toys = s.toy_standard.filter((t) => !s.undeclared && (t === 'EN71' || t === 'SI-562'));
  if (toys.length) lines.push({ text: `תקן צעצועים ${toys.map((t) => STANDARD_HE[t]).join(' / ')}` });
  if (s.toy_standard.includes('EN13613')) lines.push({ text: `תקן סקייטבורד ${STANDARD_HE.EN13613}` });
  if (s.ip_rating) lines.push({ text: splashProof(s.ip_rating) ? `${s.ip_rating}, מתאים לחדר רחצה` : `דרגת אטימות ${s.ip_rating}` });
  if (s.ce === true && !s.undeclared) lines.push({ text: 'CE' });
  if (s.power === 'wired') lines.push({ text: 'דורשת התקנה על ידי חשמלאי' });
  else if (s.power === 'plug') lines.push({ text: plugHe(s.plug_type) ? `מתחברת לשקע, תקע ${plugHe(s.plug_type)}` : 'מתחברת לשקע' });
  else if (s.power === 'battery') lines.push({ text: 'פועלת על סוללות' });
  else if (s.power === 'usb') lines.push({ text: 'הזנה בחיבור USB' });
  if (s.voltage) lines.push({ text: `מתח ${voltageHe(s.voltage)}` });
  if (s.converter === 'not-included') lines.push({ text: CONVERTER_HE });
  for (const c of certificates)
    lines.push({
      text: c.seller_claim ? `${c.name}: טענת המוכר, אין מסמך` : c.verified ? `תעודה: ${c.name}` : `תעודה: ${c.name} (לפי הספק, לא אומתה)`,
      href: c.url ?? undefined,
    });
  return lines;
}
