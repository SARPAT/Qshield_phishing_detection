import { Moon, Sun } from "lucide-react";
import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { api, MOCK } from "../api/client";
import { getTheme, setTheme } from "../lib/theme";
import { useAsync } from "../lib/useAsync";
import Logo from "./Logo";

const links = [
  { to: "/", label: "Scan", end: true },
  { to: "/history", label: "History" },
  { to: "/stats", label: "Stats" },
  { to: "/research", label: "Research" },
];

function isDark() {
  const t = getTheme();
  return t === "dark" || (t === "system" && window.matchMedia?.("(prefers-color-scheme: dark)").matches);
}

function ThemeToggle() {
  const [dark, setDark] = useState(isDark());
  return (
    <button className="icon-btn" aria-label="Toggle theme" onClick={() => { setTheme(dark ? "light" : "dark"); setDark(!dark); }}>
      {dark ? <Sun size={16} /> : <Moon size={16} />}
    </button>
  );
}

/** Only says something when the setup is not the normal live one. */
function Status() {
  const { data, error } = useAsync(() => api.health(), []);
  if (MOCK) return <span className="small faint" title="In-browser mock API. Scores come from simple heuristics, not the trained models.">Mock</span>;
  if (error) return <span className="small red">Backend offline</span>;
  const stubs = Object.values(data?.inference?.components ?? {}).filter((v) => String(v).startsWith("stub")).length;
  return stubs ? <span className="small faint" title="Some components are running as stubs">{stubs} stub{stubs > 1 ? "s" : ""}</span> : null;
}

export default function Layout() {
  return (
    <>
      <header className="bar">
        <div className="wrap">
          <NavLink to="/" className="logo"><Logo size={20} /><span>QShield</span></NavLink>
          <nav className="links">
            {links.map((l) => <NavLink key={l.to} to={l.to} end={l.end}>{l.label}</NavLink>)}
          </nav>
          <div className="bar-right"><Status /><ThemeToggle /></div>
        </div>
      </header>
      <main><div className="wrap"><Outlet /></div></main>
    </>
  );
}
