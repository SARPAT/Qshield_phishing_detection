import { BarChart3, FlaskConical, History as HistoryIcon, Monitor, Moon, ScanLine, Sun } from "lucide-react";
import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { api, MOCK } from "../api/client";
import { useAsync } from "../lib/useAsync";
import { getTheme, setTheme, type Theme } from "../lib/theme";
import Logo from "./Logo";

const links = [
  { to: "/", label: "Scan", icon: ScanLine, end: true },
  { to: "/history", label: "History", icon: HistoryIcon },
  { to: "/stats", label: "Stats", icon: BarChart3 },
  { to: "/research", label: "Research", icon: FlaskConical },
];

function Nav() {
  return (
    <nav className="nav">
      {links.map(({ to, label, icon: Icon, end }) => (
        <NavLink key={to} to={to} end={end}>
          <Icon size={18} /> {label}
        </NavLink>
      ))}
    </nav>
  );
}

function ThemeToggle() {
  const [t, setT] = useState<Theme>(getTheme());
  const next: Record<Theme, Theme> = { system: "light", light: "dark", dark: "system" };
  const Icon = t === "light" ? Sun : t === "dark" ? Moon : Monitor;
  return (
    <button
      className="btn btn-sm"
      title={`Theme: ${t}`}
      onClick={() => {
        setTheme(next[t]);
        setT(next[t]);
      }}
    >
      <Icon size={15} /> {t[0].toUpperCase() + t.slice(1)}
    </button>
  );
}

function Status() {
  const { data, error } = useAsync(() => api.health(), []);
  const comps = data?.inference?.components ?? {};
  const stubs = Object.entries(comps).filter(([, v]) => String(v).startsWith("stub"));
  let tone = "legitimate", text = "Backend connected";
  if (MOCK) [tone, text] = ["rescue", "Mock mode"];
  else if (error) [tone, text] = ["phishing", "Backend offline"];
  else if (!data) [tone, text] = ["", "Connecting…"];
  else if (stubs.length) [tone, text] = ["rescue", `${stubs.length} stub component${stubs.length > 1 ? "s" : ""}`];
  const title = MOCK
    ? "In-browser heuristics stand in for the trained models. Start without --mode mock to use the real backend."
    : Object.entries(comps).map(([k, v]) => `${k}: ${v}`).join("\n") || error;
  return (
    <span className={`pill ${tone}`} title={title}>
      <span className="dot" /> {text}
    </span>
  );
}

export default function Layout() {
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <Logo size={34} />
          <div>
            <div className="brand-name">QShield</div>
            <div className="brand-sub">Multi-modal phishing detection</div>
          </div>
        </div>
        <Nav />
        <div className="sidebar-foot">
          <Status />
          <ThemeToggle />
          <span>ABES Engineering College · 2026</span>
        </div>
      </aside>
      <header className="topbar">
        <Logo size={26} />
        <Nav />
        <span className="spacer" />
        <Status />
        <ThemeToggle />
      </header>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
