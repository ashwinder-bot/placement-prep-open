import { Bell, BookOpen, Brain, Briefcase, CalendarDays, ClipboardCheck, Code2, Database, Gauge, LayoutDashboard, ListTodo, LogOut, Menu, Mic, Moon, Network, NotebookPen, Repeat, Settings, ShieldCheck, Square, Sun, TerminalSquare, TrendingUp, Trophy, Users, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import type { User } from "../types";
import { ErrorBoundary } from "../components/ErrorBoundary";
import { attempt, Toaster } from "../components/ui";

const NAV = [
  ["Prepare", [["/", "Dashboard", LayoutDashboard], ["/today", "Daily Tracker", ListTodo], ["/dsa", "DSA Bank", Code2], ["/cs", "CS Fundamentals", BookOpen], ["/sql", "SQL & DBMS", Database], ["/system-design", "System Design", Network], ["/ai-ml", "AI / ML", Brain], ["/languages", "Languages", TerminalSquare], ["/assessments", "Online Assessments", ClipboardCheck], ["/companies", "Companies", Briefcase]]],
  ["Practise", [["/revision", "Revision", Repeat], ["/notebook", "Notes & Mistakes", NotebookPen], ["/mocks", "Mock Interviews", Mic], ["/calendar", "Calendar & Planner", CalendarDays]]],
  ["Measure", [["/analytics", "My Analytics", TrendingUp], ["/team", "Leaderboard", Trophy], ["/readiness", "Readiness Score", Gauge], ["/settings", "Settings & Team", Settings], ["/authenticator", "Authenticator", ShieldCheck]]],
] as const;

function Timer() {
  const { data } = useApi<{ running: { label: string; started_at: string } | null; now: string }>("/sessions");
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    if (!data?.running) return;
    // Both timestamps come from the server, so the browser's timezone does not matter.
    const base = Date.parse(data.now) - Date.parse(data.running.started_at);
    const seen = Date.now();
    const tick = () => setElapsed(Math.max(0, Math.floor((base + Date.now() - seen) / 1000)));
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [data]);
  if (!data?.running)
    return <button className="btn" onClick={() => attempt(api.post("/sessions/start", { label: "Study session" }))}>Start study timer</button>;
  const clock = [elapsed / 3600, (elapsed / 60) % 60, elapsed % 60].map((n) => String(Math.floor(n)).padStart(2, "0")).join(":");
  return (
    <button className="btn !border-emerald-500/50" title={data.running.label} onClick={() => attempt(api.post("/sessions/stop"))}>
      <Square size={13} className="fill-rose-500 text-rose-500" />
      <span className="tabular-nums">{clock}</span>
      <span className="hidden max-w-40 truncate text-muted sm:inline">{data.running.label}</span>
    </button>
  );
}

function Notifications() {
  const { data } = useApi<{ text: string; link: string }[]>("/notifications");
  const [open, setOpen] = useState(false);
  return (
    <div className="relative">
      <button className="btn !p-2" aria-label={`Reminders (${data?.length ?? 0})`} onClick={() => setOpen(!open)}>
        <Bell size={16} />{!!data?.length && <span className="text-xs">{data.length}</span>}
      </button>
      {open && (
        <div className="fade-in absolute right-0 z-30 mt-1 w-72 rounded-xl border border-line bg-panel p-1 shadow-lg">
          {data?.length ? data.map((n) => <Link key={n.text} to={n.link} onClick={() => setOpen(false)} className="block rounded-lg px-3 py-2 text-sm hover:bg-soft">{n.text}</Link>)
            : <p className="p-3 text-sm text-muted">Nothing needs attention.</p>}
        </div>
      )}
    </div>
  );
}

export default function AppLayout({ user, onLogout }: { user: User; onLogout: () => void }) {
  const [menu, setMenu] = useState(false);
  const [dark, setDark] = useState(() => document.documentElement.classList.contains("dark"));
  const { pathname } = useLocation();
  useEffect(() => { setMenu(false); window.scrollTo(0, 0); }, [pathname]);

  function toggleTheme() {
    document.documentElement.classList.toggle("dark", !dark);
    localStorage.setItem("theme", dark ? "light" : "dark");
    setDark(!dark);
  }

  return (
    <div className="lg:pl-60">
      <aside className={`fixed inset-y-0 left-0 z-30 flex w-60 flex-col border-r border-line bg-panel transition-transform lg:translate-x-0 ${menu ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="flex items-center justify-between p-4">
          <span className="flex items-center gap-2 font-semibold"><Users size={18} className="text-accent" />Placement Prep</span>
          <button className="btn !p-1 lg:hidden" onClick={() => setMenu(false)} aria-label="Close menu"><X size={16} /></button>
        </div>
        <nav className="flex-1 overflow-y-auto px-2 pb-4">
          {NAV.map(([group, items]) => (
            <div key={group} className="mb-3">
              <div className="px-2 py-1 text-xs font-medium text-muted">{group}</div>
              {items.map(([to, label, Icon]) => (
                <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => `flex items-center gap-2.5 rounded-lg px-2 py-1.5 text-sm ${isActive ? "bg-soft font-medium text-accent" : "hover:bg-soft"}`}>
                  <Icon size={16} />{label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="flex items-center justify-between border-t border-line p-3 text-sm">
          <span className="truncate">{user.name}</span>
          <button className="btn !p-1.5" aria-label="Sign out" onClick={onLogout}><LogOut size={15} /></button>
        </div>
      </aside>
      {menu && <div className="fixed inset-0 z-20 bg-black/40 lg:hidden" onClick={() => setMenu(false)} />}
      <header className="sticky top-0 z-10 flex items-center justify-between gap-2 border-b border-line bg-bg/90 px-4 py-2 backdrop-blur">
        <button className="btn !p-2 lg:hidden" onClick={() => setMenu(true)} aria-label="Open menu"><Menu size={16} /></button>
        <div className="ml-auto flex items-center gap-2">
          <Timer /><Notifications />
          <button className="btn !p-2" onClick={toggleTheme} aria-label="Toggle dark mode">{dark ? <Sun size={16} /> : <Moon size={16} />}</button>
        </div>
      </header>
      <main className="mx-auto max-w-6xl p-4 sm:p-6"><ErrorBoundary key={pathname}><Outlet /></ErrorBoundary></main>
      <Toaster />
    </div>
  );
}
