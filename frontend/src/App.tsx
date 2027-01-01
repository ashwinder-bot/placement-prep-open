import { lazy, Suspense, useEffect, useState } from "react";
import { Route, Routes, useNavigate } from "react-router-dom";
import { QuestionDrawerProvider } from "./components/QuestionDrawer";
import { Empty, ErrorBox, Loading } from "./components/ui";
import AppLayout from "./layouts/AppLayout";
import Login from "./pages/Login";
import { api, ApiError } from "./services/api";
import type { User } from "./types";

const Dashboard = lazy(() => import("./pages/Dashboard"));
const Today = lazy(() => import("./pages/Today"));
const Bank = lazy(() => import("./pages/Bank"));
const Assessments = lazy(() => import("./pages/Assessments"));
const Companies = lazy(() => import("./pages/Companies"));
const Revision = lazy(() => import("./pages/Revision"));
const Notebook = lazy(() => import("./pages/Notebook"));
const Mocks = lazy(() => import("./pages/Mocks"));
const CalendarPage = lazy(() => import("./pages/Calendar"));
const Analytics = lazy(() => import("./pages/Analytics"));
const Compare = lazy(() => import("./pages/Compare"));
const Readiness = lazy(() => import("./pages/Readiness"));
const Settings = lazy(() => import("./pages/Settings"));
const Authenticator = lazy(() => import("./pages/Authenticator"));

export default function App() {
  const [user, setUser] = useState<User | null>();
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const load = () => {
    setError("");
    api.get<User>("/auth/me").then(setUser).catch((e: ApiError) => (e.status === 401 ? setUser(null) : setError(e.message)));
  };
  useEffect(() => {
    load();
    const out = () => setUser(null);
    window.addEventListener("signed-out", out);
    return () => window.removeEventListener("signed-out", out);
  }, []);

  if (error) return <div className="mx-auto max-w-md p-8"><ErrorBox message={error} retry={load} /></div>;
  if (user === undefined) return <Loading />;
  if (user === null) return <Login onLogin={setUser} />;

  return (
    <QuestionDrawerProvider>
      <Suspense fallback={<Loading />}>
        <Routes>
          <Route element={<AppLayout user={user} onLogout={async () => { await api.post("/auth/logout"); setUser(null); navigate("/"); }} />}>
            <Route index element={<Dashboard />} />
            <Route path="today" element={<Today />} />
            <Route path="dsa" element={<Bank key="dsa" track="dsa" title="DSA Question Bank" />} />
            <Route path="cs" element={<Bank key="cs" track="cs" title="Computer Science Fundamentals" />} />
            <Route path="sql" element={<Bank key="sql" track="sql" title="SQL & DBMS" />} />
            <Route path="system-design" element={<Bank key="sd" track="sysdesign" title="System Design" />} />
            <Route path="ai-ml" element={<Bank key="ai" track="aiml" title="AI / ML Preparation" />} />
            <Route path="languages" element={<Bank key="lang" track="lang" title="Programming Languages" language={user.preferred_language} />} />
            <Route path="assessments" element={<Assessments />} />
            <Route path="companies" element={<Companies />} />
            <Route path="revision" element={<Revision />} />
            <Route path="notebook" element={<Notebook />} />
            <Route path="mocks" element={<Mocks me={user} />} />
            <Route path="calendar" element={<CalendarPage />} />
            <Route path="analytics" element={<Analytics />} />
            <Route path="team" element={<Compare />} />
            <Route path="readiness" element={<Readiness />} />
            <Route path="settings" element={<Settings user={user} onUser={setUser} />} />
            <Route path="authenticator" element={<Authenticator user={user} onUser={setUser} />} />
            <Route path="*" element={<Empty>This page does not exist.</Empty>} />
          </Route>
        </Routes>
      </Suspense>
    </QuestionDrawerProvider>
  );
}
