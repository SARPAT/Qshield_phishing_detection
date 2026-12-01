import { NavLink, Outlet } from "react-router-dom";
import { useState } from "react";
import { api, MOCK } from "../api/client";
import { getTheme, setTheme, type Theme } from "../lib/theme";
import { useAsync } from "../lib/useAsync";
import Logo from "./Logo";

const links = [
  { to: "/", label: "Scan", end: true },
  { to: "/history", label: "History" },
  { to: "/stats", label: "Stats" },
  { to: "/research", label: "Research" },
];

function ThemeToggle() {
  const [t, setT] = useState<Theme>(getTheme());
  const next: Record<Theme, Theme> = { system: "light", light: "dark", dark: "system" };
  const label: Record<Theme, string> = { system: "Auto", light: "Light", dark: "Dark" };
  return (
    <button className="linkbtn" title="Switch theme" onClick={() => { setTheme(next[t]); setT(next[t]); }}>
      ◐ {label[t]}
    </button>
  );
}

function Status() {
  const { data, error } = useAsync(() => api.health(), []);
  const comps = data?.inference?.components ?? {};
  const stubs = Object.entries(comps).filter(([, v]) => String(v).startsWith("stub"));
  let cls = "ok", text = "Live";
  if (MOCK) [cls, text] = ["warn", "Mock data"];
  else if (error) [cls, text] = ["bad", "Backend offline"];
  else if (!data) [cls, text] = ["", "Connecting"];
  else if (stubs.length) [cls, text] = ["warn", `Live · ${stubs.length} stub`];
  const title = MOCK
    ? "In-browser mock API: real QR decoding, heuristic scorers in place of the trained models."
    : Object.entries(comps).map(([k, v]) => `${k}: ${v}`).join("\n") || error;
  return <span className={`status ${cls}`} title={title}><i />{text}</span>;
}

export default function Layout() {
  return (
    <>
      <header className="topbar">
        <div className="wrap">
          <NavLink to="/" className="wordmark"><Logo size={18} /> QSHIELD</NavLink>
          <nav className="nav">
            {links.map((l) => <NavLink key={l.to} to={l.to} end={l.end}>{l.label}</NavLink>)}
          </nav>
          <div className="right">
            <Status />
            <ThemeToggle />
          </div>
        </div>
      </header>
      <main className="page">
        <div className="wrap"><Outlet /></div>
      </main>
      <footer className="footer">
        <div className="wrap">
          <span>QShield · multi-modal phishing detection with OCR and QR-code analysis</span>
          <span>ABES Engineering College · 2026</span>
        </div>
      </footer>
    </>
  );
}
