// The backend sends and expects dates as YYYY-MM-DD text.

/** Today's date in India, whatever time zone the computer uses. */
export function todayInIndia(now = new Date()): string {
  // The en-CA format is YYYY-MM-DD.
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata" }).format(now);
}

const DISPLAY = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC", // the text is read as UTC, so show it as UTC too
});

/** "2026-12-23" becomes "23 Dec 2026". */
export function formatDate(date: string): string {
  return DISPLAY.format(new Date(date));
}
