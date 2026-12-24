import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Navigate,
} from "react-router-dom";
import { api, setToken } from "./api";
import { Login, Dashboard, Violations, Workflow, Quality, PolicyChat } from "./pages";
import "./styles.css";

function App() {
  const [user, setUser] = useState(null);
  const [expired, setExpired] = useState(false);
  function logout() {
    setToken("");
    setUser(null);
  }
  useEffect(() => {
    const handler = () => {
      logout();
      setExpired(true);
    };
    window.addEventListener("session-expired", handler);
    return () => window.removeEventListener("session-expired", handler);
  }, []);
  async function signIn(username, password) {
    const data = await api("/auth/token", {
      method: "POST",
      body: new URLSearchParams({ username, password }),
    });
    setToken(data.access_token);
    try {
      setUser(await api("/auth/me"));
      setExpired(false);
    } catch (e) {
      setToken("");
      throw e;
    }
  }
  if (!user) return <Login onLogin={signIn} expired={expired} />;
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">P</span>
          <div>
            PolicyGuard<small>Governance workspace</small>
          </div>
        </div>
        <div className="workspace">
          <span className="status-dot" />
          Synthetic cloud inventory
        </div>
        <nav aria-label="Main navigation">
          <NavLink to="/" end>
            Overview
          </NavLink>
          <NavLink to="/violations">Violations</NavLink>
          <NavLink to="/remediations">Remediations</NavLink>
          {user.role === "approver" && (
            <NavLink to="/approvals">Approval queue</NavLink>
          )}
          <NavLink to="/quality">Data quality</NavLink>
          <NavLink to="/chat">Policy chat</NavLink>
        </nav>
        <div className="sidebar-bottom">
          <p>
            Simulation only
            <small>Decisions never change real cloud resources.</small>
          </p>
          <div className="account">
            <span className="avatar">{user.username[0].toUpperCase()}</span>
            <div>
              {user.username}
              <small>{user.role}</small>
            </div>
          </div>
          <button className="logout" onClick={logout}>
            Sign out
          </button>
        </div>
      </aside>
      <main>
        <header className="topbar">
          <span>
            Cloud governance / <strong>PolicyGuard</strong>
          </span>
          <span className="pill neutral">Local environment</span>
        </header>
        <div className="content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/violations" element={<Violations />} />
            <Route path="/remediations" element={<Workflow user={user} />} />
            <Route
              path="/approvals"
              element={
                user.role === "approver" ? (
                  <Workflow user={user} approvals />
                ) : (
                  <Navigate to="/" />
                )
              }
            />
            <Route path="/quality" element={<Quality />} />
            <Route path="/chat" element={<PolicyChat />} />
            <Route path="*" element={<Navigate to="/" />} />
          </Routes>
        </div>
        <footer>
          PolicyGuard / Synthetic data / Human-approved simulations
        </footer>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);

