// Money is always a whole number of paise. Decimals such as 1.15 are never used
// in calculations, because 1.15 * 100 is 114.99999999999999 in JavaScript.

const MAX_PAISE = 10 ** 12; // the backend's limit: 1,000 crore rupees

// Digits, with optional commas that end in a group of three (1,25,000), and up
// to two decimals. "1,50" is refused, because it could mean 1.50 or 150.
const RUPEES = /^(\d+|\d{1,3}(?:,\d{2,3})*,\d{3})(?:\.(\d{1,2}))?$/;

/** Turn typed rupees into paise, or null if it isn't a valid amount. */
export function parseRupees(text: string): number | null {
  const match = RUPEES.exec(text.trim());
  if (!match) return null;
  const rupees = Number(match[1].replaceAll(",", ""));
  const paise = Number((match[2] ?? "").padEnd(2, "0")); // "5" means 50 paise
  const total = rupees * 100 + paise;
  return total > 0 && total <= MAX_PAISE ? total : null;
}

function split(paise: number): [rupees: number, rest: string] {
  const rest = paise % 100;
  return [(paise - rest) / 100, String(rest).padStart(2, "0")];
}

/** 12500050 becomes "₹1,25,000.50". */
export function formatRupees(paise: number): string {
  const [rupees, rest] = split(paise);
  return `₹${rupees.toLocaleString("en-IN")}.${rest}`;
}

/** 12500050 becomes "125000.50", ready to edit in the form. */
export function toRupeesInput(paise: number): string {
  return split(paise).join(".");
}
