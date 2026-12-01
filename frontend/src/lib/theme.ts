export type Theme = "light" | "dark" | "system";
const KEY = "qshield.theme";

export function getTheme(): Theme {
  try {
    return (localStorage.getItem(KEY) as Theme) || "system";
  } catch {
    return "system";
  }
}
export function setTheme(t: Theme) {
  try {
    localStorage.setItem(KEY, t);
  } catch { /* ignore */ }
  apply(t);
}
function apply(t: Theme) {
  if (t === "system") document.documentElement.removeAttribute("data-theme");
  else document.documentElement.setAttribute("data-theme", t);
}
export function initTheme() {
  apply(getTheme());
}
