// localStorage survives a page refresh, but any script on the page can read it.
// That is why this app must never render raw HTML.
const KEY = "expense-tracker-token";

export const getToken = () => localStorage.getItem(KEY);
export const saveToken = (token: string) => localStorage.setItem(KEY, token);
export const clearToken = () => localStorage.removeItem(KEY);
