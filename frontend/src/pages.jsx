import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, qs } from "./api";

const number = (n) => new Intl.NumberFormat().format(n ?? 0);
const label = (s) => s?.replaceAll("_", " ") || "—";
function useData(path, revision = 0) {
  const [data, setData] = useState(null),
    [error, setError] = useState(""),
    [loading, setLoading] = useState(true);
  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api(path)
      .then((d) => {
        if (active) setData(d);
      })
      .catch((e) => {
        if (active) setError(e.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [path, revision]);
  return { data, error, loading };
}
function Feedback({ state, children }) {
  if (state.loading)
    return (
      <div className="state" role="status">
        Loading workspace data…
      </div>
    );
  if (state.error)
    return (
      <div className="error" role="alert">
        {state.error}
      </div>
    );
  return children;
}
function Heading({ eyebrow, title, description, action }) {
  return (
    <div className="page-heading">
      <div>
        {eyebrow && <div className="eyebrow">{eyebrow}</div>}
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {action}
    </div>
  );
}
function Select({ label: caption, value, onChange, values, emptyLabel }) {
  return (
    <label className="filter-label">
      {caption}
      <select
        aria-label={caption}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        <option value="">{emptyLabel || `All ${caption.toLowerCase()}`}</option>
        {values.map((v) => (
          <option key={v.value ?? v} value={v.value ?? v}>
            {v.label ?? v}
          </option>
        ))}
      </select>
    </label>
  );
}
function Pager({ data, page, setPage }) {
  const pages = Math.max(1, Math.ceil(data.total / data.page_size));
  return (
    <div className="pager">
      <span>
        {number(data.total)} results / Page {page} of {pages}
      </span>
      <div>
        <button disabled={page <= 1} onClick={() => setPage(page - 1)}>
          Previous
        </button>
        <button disabled={page >= pages} onClick={() => setPage(page + 1)}>
          Next
        </button>
      </div>
    </div>
  );
}
function Pill({ value }) {
  return (
    <span
      className={
        "pill " +
        (value === "HIGH" || value === "FAIL" || value === "REJECTED" || value === "EXPIRED"
          ? "danger"
          : value === "MEDIUM" || value === "PENDING" || value === "EXPIRING_SOON" || value === "NOT_STARTED"
            ? "warning"
            : "success")
      }
    >
      {label(value)}
    </span>
  );
}

export function Login({ onLogin, expired }) {
  const [username, setUsername] = useState("engineer"),
    [password, setPassword] = useState(""),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const submittedPassword = password;
      setPassword("");
      await onLogin(username, submittedPassword);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="login-shell">
      <section className="login-story">
        <div className="brand">
          <span className="brand-mark">P</span>PolicyGuard
        </div>
        <div>
          <div className="eyebrow">CLOUD GOVERNANCE, EXPLAINED</div>
          <h1>
            A clearer view.
            <br />A considered decision.
          </h1>
          <p>
            Understand your cloud posture, investigate policy violations, and
            review every proposed change.
          </p>
          <div className="story-grid">
            <span>30 days of history</span>
            <span>12 policy checks</span>
            <span>Human approval</span>
          </div>
        </div>
        <small>
          Built for fictional infrastructure. Every change is simulated.
        </small>
      </section>
      <section className="login-panel">
        <form onSubmit={submit}>
          <div className="eyebrow">YOUR WORKSPACE</div>
          <h2>Welcome back</h2>
          <p>Sign in to review your cloud inventory.</p>
          {expired && (
            <div className="notice">
              Your session expired. Please sign in again.
            </div>
          )}
          {error && (
            <div className="error" role="alert">
              {error}
            </div>
          )}
          <label>
            Username
            <input
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>
          <button className="primary full" disabled={busy}>
            {busy ? "Signing in…" : "Sign in to workspace "}
          </button>
          <p className="hint">
            Use your local engineer or approver credentials. Sessions stay in
            memory and end on refresh.
          </p>
        </form>
      </section>
    </div>
  );
}

export function Dashboard() {
  const [account, setAccount] = useState(""),
    [team, setTeam] = useState(""),
    [rule, setRule] = useState(""),
    [date, setDate] = useState(""),
    [group, setGroup] = useState("account");
  const options = useData("/filters");
  const state = useData(
    "/posture?" + qs({ account, team, rule, snapshot_date: date, group_by: group }),
  );
  const latest = state.data?.latest;
  return (
    <>
      <Heading
        eyebrow="POSTURE OVERVIEW"
        title="Know where you stand."
        description="Observed compliance across your synthetic cloud inventory."
        action={
          <Link className="primary" to="/violations">
            Explore violations ↗
          </Link>
        }
      />
      <Feedback state={options}>
        {options.data && (
          <div className="filters">
            <Select
              label="Accounts"
              value={account}
              onChange={setAccount}
              values={options.data.accounts}
            />
            <Select
              label="Teams"
              value={team}
              onChange={setTeam}
              values={options.data.teams}
            />
            <Select
              label="Rules"
              value={rule}
              onChange={setRule}
              values={options.data.rules.map((r) => ({
                value: r.code,
                label: r.title,
              }))}
            />
            <Select
              label="Snapshot date"
              value={date}
              onChange={setDate}
              values={options.data.dates}
              emptyLabel="Latest snapshot"
            />
            <button
              onClick={() => {
                setAccount("");
                setTeam("");
                setRule("");
                setDate("");
              }}
            >
              Reset filters
            </button>
          </div>
        )}
      </Feedback>
      <Feedback state={state}>
        {!latest ? (
          <div className="state">No observations match these filters.</div>
        ) : (
          <>
            <div className="stats">
              <article className="stat feature">
                <span>Compliance score</span>
                <strong>
                  {latest.score ?? "—"}
                  <small>%</small>
                </strong>
                <p>Applicable checks passed</p>
              </article>
              <article className="stat">
                <span>Failed checks</span>
                <strong>{number(latest.failed)}</strong>
                <p>Require investigation</p>
              </article>
              <article className="stat">
                <span>Passed checks</span>
                <strong>{number(latest.passed)}</strong>
                <p>Meet the current policies</p>
              </article>
              <article className="stat">
                <span>Snapshot date</span>
                <strong className="date-stat">{latest.day}</strong>
                <p>Simulated historical observation</p>
              </article>
            </div>
            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h2>Compliance over time</h2>
                  <p>
                    {state.data.trend.length} daily observations / equal-weight
                    checks
                  </p>
                </div>
                <span className="legend">
                  <i />
                  Pass rate
                </span>
              </div>
              <div
                className="chart"
                role="img"
                aria-label="Daily compliance percentages"
              >
                <div className="chart-scale">
                  <span>100%</span>
                  <span>50%</span>
                  <span>0%</span>
                </div>
                <div className="bars">
                  {state.data.trend.map((r, i) => (
                    <div className="bar-column" key={r.day}>
                      <div
                        tabIndex="0"
                        role="button"
                        aria-pressed={r.day === latest.day}
                        className={`bar${r.day === latest.day ? " selected" : ""}`}
                        style={{ height: `${r.score || 0}%` }}
                        title={`${r.day}: ${r.score}%`}
                        aria-label={`${r.day}: ${r.score}%`}
                        onClick={() => setDate(r.day)}
                        onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setDate(r.day); } }}
                      >
                        <span>{r.score}%</span>
                      </div>
                      <small>
                        {i % 5 === 0 || i === state.data.trend.length - 1
                          ? r.day.slice(8)
                          : ""}
                      </small>
                    </div>
                  ))}
                </div>
              </div>
              <div className="chart-caption">
                  {state.data.trend[0].day} - {state.data.trend.at(-1).day} / selected: {latest.day}
              </div>
            </section>
            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h2>Where to focus</h2>
                  <p>{latest.day} snapshot, grouped for accountability</p>
                </div>
                <select
                  aria-label="Group by"
                  value={group}
                  onChange={(e) => setGroup(e.target.value)}
                >
                  <option value="account">By account</option>
                  <option value="team">By team</option>
                  <option value="rule">By rule</option>
                </select>
              </div>
              <div className="group-list">
                {state.data.groups.map((g) => (
                  <div className="group-row" key={g.name}>
                    <strong>{label(g.name)}</strong>
                    <div className="progress">
                      <span style={{ width: `${g.score || 0}%` }} />
                    </div>
                    <b>{g.score ?? "—"}%</b>
                    <span>{number(g.failed)} failed</span>
                  </div>
                ))}
              </div>
            </section>
            <div className="notice">
              Exceptions and simulated corrections never rewrite observed
              compliance.
            </div>
          </>
        )}
      </Feedback>
    </>
  );
}

export function Violations() {
  const options = useData("/filters");
  const [values, setValues] = useState({}),
    [page, setPage] = useState(1),
    [selected, setSelected] = useState(null);
  const state = useData("/violations?" + qs({ ...values, page }));
  function change(k, v) {
    setValues({ ...values, [k]: v });
    setPage(1);
  }
  return (
    <>
      <Heading
        eyebrow="INVESTIGATION"
        title="Violation explorer"
        description="Trace a failed check back to its resource and daily observation."
      />
      <div className="filters">
        <label className="filter-label">
          Search resource
          <input
            placeholder="Resource ID…"
            value={values.search || ""}
            onChange={(e) => change("search", e.target.value)}
          />
        </label>
        <Select
          label="Severity"
          value={values.severity || ""}
          onChange={(v) => change("severity", v)}
          values={["HIGH", "MEDIUM", "LOW"]}
        />
        {options.data && (
          <>
            <Select
              label="Accounts"
              value={values.account || ""}
              onChange={(v) => change("account", v)}
              values={options.data.accounts}
            />
            <Select
              label="Teams"
              value={values.team || ""}
              onChange={(v) => change("team", v)}
              values={options.data.teams}
            />
            <Select
              label="Rules"
              value={values.rule || ""}
              onChange={(v) => change("rule", v)}
              values={options.data.rules.map((r) => ({
                value: r.code,
                label: r.title,
              }))}
            />
            <Select
              label="Dates"
              emptyLabel="Latest snapshot"
              value={values.snapshot_date || ""}
              onChange={(v) => change("snapshot_date", v)}
              values={options.data.dates}
            />
            <Select
              label="Types"
              value={values.type || ""}
              onChange={(v) => change("type", v)}
              values={options.data.types || []}
            />
            <Select
              label="Regions"
              value={values.region || ""}
              onChange={(v) => change("region", v)}
              values={options.data.regions || []}
            />
          </>
        )}
        <button
          onClick={() => {
            setValues({});
            setPage(1);
          }}
        >
          Reset
        </button>
      </div>
      {options.error && <div className="error">{options.error}</div>}
      <Feedback state={state}>
        {state.data && (
          <section className="panel table-panel">
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Resource / account</th>
                    <th>Policy</th>
                    <th>Severity</th>
                    <th>Team</th>
                    <th>Observed</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {state.data.items.map((r) => (
                    <tr key={r.id}>
                      <td>
                        <strong>{r.resource_id}</strong>
                        <small>
                          {r.account} / {r.region}
                        </small>
                      </td>
                      <td>
                        {r.title}
                        <small>{r.rule_code}</small>
                      </td>
                      <td>
                        <Pill value={r.severity} />
                      </td>
                      <td>{r.team || "Unassigned"}</td>
                      <td>{r.snapshot_date}</td>
                      <td>
                        <button onClick={() => setSelected(r)}>Review </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!state.data.total && (
              <div className="state">No violations match your filters.</div>
            )}
            <Pager data={state.data} page={page} setPage={setPage} />
          </section>
        )}
      </Feedback>
      {selected && (
        <DraftPanel resource={selected} close={() => setSelected(null)} />
      )}
    </>
  );
}

const confirmedTagFields = {
  OWNER_REQUIRED: "owner",
  TEAM_REQUIRED: "team",
  ENV_REQUIRED: "environment",
  ENV_ALLOWED: "environment",
  COST_CENTER_REQUIRED: "cost centre",
  PROJECT_REQUIRED: "project",
  PROD_CLASSIFICATION: "data classification",
};

function OwnerHint({ violationId, onUse }) {
  const state = useData(`/violations/${violationId}/owner-suggestion`);
  return (
    <Feedback state={state}>
      {state.data && (
        <div className="notice">
          <strong>Owner suggestion:</strong> {state.data.basis}
          {state.data.suggested_owner && (
            <button type="button" onClick={() => onUse(state.data.suggested_owner)}>
              Copy suggested owner to form
            </button>
          )}
        </div>
      )}
    </Feedback>
  );
}

function DraftPanel({ resource: r, close }) {
  const tagField = confirmedTagFields[r.rule_code];
  const [kind, setKind] = useState("FIX"),
    [value, setValue] = useState(""),
    [note, setNote] = useState(""),
    [owner, setOwner] = useState(r.owner || ""),
    [controls, setControls] = useState(""),
    [days, setDays] = useState(7),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [saved, setSaved] = useState(null);
  const [suggestionUsed, setSuggestionUsed] = useState(false),
    [ownerConfirmed, setOwnerConfirmed] = useState(false);
  async function submit(e, agentMode = false) {
    e.preventDefault();
    if (kind === "EXCEPTION" && (!owner.trim() || !controls.trim() || !note.trim())) {
      setError("A temporary exception needs a responsible owner, compensating controls, and a reason.");
      return;
    }
    if (kind === "FIX" && tagField && !value.trim()) {
      setError(`Enter the verified ${tagField} tag value before requesting a simulated fix.`);
      return;
    }
    if (kind === "FIX" && suggestionUsed && !ownerConfirmed) {
      setError("Confirm that you verified the suggested owner before submitting.");
      return;
    }
    const form = agentMode ? e.currentTarget.form : e.currentTarget;
    if (!form.reportValidity()) return;
    setBusy(true);
    setError("");
    const start = new Date();
    try {
      const result = await api(agentMode ? `/agent-runs/${r.id}` : `/remediations/${r.id}/draft`, {
        method: "POST",
        body: JSON.stringify({
          kind,
          note,
          value,
          owner,
          controls,
          ...(kind === "EXCEPTION"
            ? {
                valid_from: start.toISOString(),
                valid_until: new Date(
                  start.getTime() + Number(days) * 86400000,
                ).toISOString(),
              }
            : {}),
        }),
      });
      setSaved(agentMode ? { id: result.remediation_id, runId: result.id, trace: result.trace } : result);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="overlay" onClick={close}>
      <section
        className="drawer"
        role="dialog"
        aria-modal="true"
        aria-label="Review violation"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="panel-heading">
          <h2>Review violation</h2>
          <button aria-label="Close review" onClick={close}>
            ×
          </button>
        </div>
        <Pill value={r.severity} />
        <h3>{r.title}</h3>
        <p className="mono">{r.resource_id}</p>
        <dl>
          <dt>Owner</dt>
          <dd>{r.owner || "Missing"}</dd>
          <dt>Environment</dt>
          <dd>{r.environment || "Missing"}</dd>
          <dt>Encrypted</dt>
          <dd>{String(r.encrypted)}</dd>
          <dt>Public access</dt>
          <dd>{String(r.public_access)}</dd>
          <dt>Last used</dt>
          <dd>{r.last_used}</dd>
        </dl>
        {saved ? (
          <div className="success-box">
            <h3>Proposal #{saved.id} submitted</h3>
            <p>
              Awaiting an independent approver. Original observations remain
              unchanged.
            </p>
            <Link to="/remediations" onClick={close}>
              Open remediations{" "}
            </Link>
            {saved.trace && <AgentTrace run={{ id: saved.runId, trace: saved.trace, status: "PENDING_REVIEW" }} />}
          </div>
        ) : (
          <form onSubmit={(e) => submit(e, false)}>
            <div className="notice">
              Manual proposal or bounded local AI investigation; both require independent approval.
            </div>
            <label>
              Request type
              <select value={kind} onChange={(e) => setKind(e.target.value)}>
                <option value="FIX">Simulated fix</option>
                <option value="EXCEPTION">Temporary exception</option>
              </select>
            </label>
            {kind === "FIX" ? (
              <>
              {r.rule_code === "OWNER_REQUIRED" && (
                <OwnerHint violationId={r.id} onUse={(name) => {
                  setValue(name);
                  setSuggestionUsed(true);
                  setOwnerConfirmed(false);
                }} />
              )}
              <label>
                {tagField ? `Confirmed ${tagField} tag value` : "Confirmed tag value (for tag corrections)"}
                <input
                  value={value}
                  onChange={(e) => { setValue(e.target.value); setSuggestionUsed(false); setOwnerConfirmed(false); }}
                  placeholder={tagField ? `Enter the verified ${tagField}` : "Leave empty for configuration fixes"}
                  required={Boolean(tagField)}
                  maxLength={120}
                />
              </label>
              {suggestionUsed && <label>
                <input type="checkbox" checked={ownerConfirmed} onChange={(e) => setOwnerConfirmed(e.target.checked)} />
                I verified this owner's identity before proposing a fix
              </label>}
              </>
            ) : (
              <>
                <label>
                  Responsible owner
                  <input
                    required
                    value={owner}
                    onChange={(e) => setOwner(e.target.value)}
                  />
                </label>
                <label>
                  Compensating controls
                  <textarea
                    required
                    value={controls}
                    onChange={(e) => setControls(e.target.value)}
                  />
                </label>
                <label>
                  Duration in days
                  <input
                    required
                    type="number"
                    min="1"
                    max="30"
                    value={days}
                    onChange={(e) => setDays(e.target.value)}
                  />
                </label>
              </>
            )}
            <label>
              Reason / review notes
              <textarea
                required={kind === "EXCEPTION"}
                maxLength={2000}
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
            </label>
            {error && (
              <div className="error" role="alert">
                {error}
              </div>
            )}
            <button className="primary full" disabled={busy}>
              {busy ? "Submitting…" : "Submit for human review"}
            </button>
            <button type="button" disabled={busy} onClick={(e) => submit(e, true)}>
              {busy ? "Investigating…" : "Investigate with local agent"}
            </button>
          </form>
        )}
      </section>
    </div>
  );
}

export function Exceptions({ user }) {
  const [withinDays, setWithinDays] = useState("7"),
    [status, setStatus] = useState(""),
    [page, setPage] = useState(1),
    [revision, setRevision] = useState(0),
    [selected, setSelected] = useState(null);
  const state = useData("/exceptions/expiry?" + qs({ within_days: withinDays, state: status, page }), revision);
  return (
    <>
      <Heading title="Exception expiry" description="Approved temporary exceptions remain in the audit history. This view checks their dates when you open or refresh it; it does not send notifications." />
      <div className="filters">
        <Select label="Expiring within" value={withinDays} onChange={(v) => { setWithinDays(v || "7"); setPage(1); }}
          emptyLabel="7 days" values={[{value:"3",label:"3 days"},{value:"7",label:"7 days"},{value:"14",label:"14 days"},{value:"30",label:"30 days"}]} />
        <Select label="State" value={status} onChange={(v) => { setStatus(v); setPage(1); }}
          values={["NOT_STARTED", "ACTIVE", "EXPIRING_SOON", "EXPIRED"]} />
        <button onClick={() => setRevision(revision + 1)}>Refresh</button>
      </div>
      <Feedback state={state}>
        {state.data && <section className="panel table-panel">
          <p className="notice">
            Not started: {state.data.counts.NOT_STARTED} · Active: {state.data.counts.ACTIVE} ·
            Expiring within {withinDays} days: {state.data.counts.EXPIRING_SOON} ·
            Expired: {state.data.counts.EXPIRED}
          </p>
          <div className="table-scroll"><table>
            <thead><tr><th>Resource</th><th>Rule</th><th>Responsible owner</th><th>Starts</th><th>Ends</th><th>State</th><th /></tr></thead>
            <tbody>{state.data.items.map((r) => <tr key={r.id}>
              <td className="mono">{r.resource_id}</td><td>{label(r.rule_code)}</td>
              <td>{r.owner}</td><td>{new Date(r.valid_from).toLocaleString()}</td>
              <td>{new Date(r.valid_until).toLocaleString()}</td><td><Pill value={r.state} /></td>
              <td><button onClick={() => setSelected(r.remediation_id)}>Open proposal</button></td>
            </tr>)}</tbody>
          </table></div>
          {!state.data.total && <div className="state">No approved exceptions match this view.</div>}
          <Pager data={state.data} page={page} setPage={setPage} />
        </section>}
      </Feedback>
      {selected && <ReviewPanel id={selected} user={user} close={() => setSelected(null)}
        changed={() => setRevision(revision + 1)} />}
    </>
  );
}

export function Workflow({ user, approvals = false }) {
  const [status, setStatus] = useState(approvals ? "PENDING" : ""),
    [page, setPage] = useState(1),
    [revision, setRevision] = useState(0),
    [selected, setSelected] = useState(null);
  useEffect(() => {
    setStatus(approvals ? "PENDING" : "");
    setPage(1);
    setSelected(null);
  }, [approvals]);
  const state = useData("/remediations?" + qs({ status, page }), revision);
  return (
    <>
      <Heading
        eyebrow="HUMAN OVERSIGHT"
        title={approvals ? "Approval queue" : "Remediation workspace"}
        description="Review proposed changes, policy evidence and the complete decision history."
      />
      <div className="filters">
        <Select
          label="Status"
          value={status}
          onChange={(v) => {
            setStatus(v);
            setPage(1);
          }}
          values={["PENDING", "EXECUTED_SIMULATED", "GRANTED", "REJECTED"]}
        />
        <button onClick={() => setRevision(revision + 1)}>Refresh</button>
      </div>
      <Feedback state={state}>
        {state.data && (
          <section className="panel table-panel">
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Request</th>
                    <th>Policy</th>
                    <th>Requested by</th>
                    <th>Status</th>
                    <th>Created</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {state.data.items.map((r) => (
                    <tr key={r.id}>
                      <td>
                        <strong>
                          #{r.id} / {r.kind}
                        </strong>
                        <small>{r.proposal.source}</small>
                      </td>
                      <td>{label(r.rule_code)}</td>
                      <td>{r.requester}</td>
                      <td>
                        <Pill value={r.status} />
                        {r.status === "GRANTED" && (
                          <small>
                            {r.exception_active
                              ? "Active exception"
                              : "Not currently active"}
                          </small>
                        )}
                      </td>
                      <td>{new Date(r.created_at).toLocaleDateString()}</td>
                      <td>
                        <button onClick={() => setSelected(r.id)}>Open </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!state.data.total && (
              <div className="state">
                No requests here yet. Submit a proposal from the violation
                explorer.
              </div>
            )}
            <Pager data={state.data} page={page} setPage={setPage} />
          </section>
        )}
      </Feedback>
      {selected && (
        <ReviewPanel
          id={selected}
          user={user}
          close={() => setSelected(null)}
          changed={() => setRevision(revision + 1)}
        />
      )}
    </>
  );
}

function AgentTrace({ run }) {
  return <section aria-label="Agent tool trace"><h3>Agent run #{run.id}</h3><p>{run.status}</p>
    <ol className="audit">{run.trace.map((step, i) => <li key={i}>
      <strong>{step.tool || "Error"}</strong><pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify(step.output || step.error, null, 2)}</pre>
    </li>)}</ol></section>;
}

function AgentTraceLoader({ id }) {
  const state = useData(`/agent-runs/${id}`);
  return <Feedback state={state}>{state.data && <AgentTrace run={state.data} />}</Feedback>;
}

function ReviewPanel({ id, user, close, changed }) {
  const [revision, setRevision] = useState(0),
    [reason, setReason] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const state = useData(`/remediations/${id}`, revision);
  const r = state.data;
  async function decide(action) {
    setBusy(true);
    setError("");
    try {
      await api(`/remediations/${id}/${action}`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      });
      setRevision(revision + 1);
      changed();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="overlay" onClick={close}>
      <section
        className="drawer"
        role="dialog"
        aria-modal="true"
        aria-label="Proposal review"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="panel-heading">
          <h2>Proposal #{id}</h2>
          <button aria-label="Close proposal" onClick={close}>
            ×
          </button>
        </div>
        <Feedback state={state}>
          {r && (
            <>
              <Pill value={r.status} />
              <h3>{r.proposal.summary}</h3>
              <p>{r.proposal.note || "No additional notes."}</p>
              {r.proposal.steps && <><h3>Proposed steps</h3><ol>{r.proposal.steps.map((step, i) => <li key={i}>{step}</li>)}</ol></>}
              {r.proposal.value && (
                <p>
                  <strong>Confirmed value:</strong> {r.proposal.value}
                </p>
              )}
              {r.kind === "EXCEPTION" && (
                <dl>
                  <dt>Owner</dt>
                  <dd>{r.proposal.owner}</dd>
                  <dt>Controls</dt>
                  <dd>{r.proposal.controls}</dd>
                  <dt>Valid until</dt>
                  <dd>{r.proposal.valid_until}</dd>
                </dl>
              )}
              <h3>Policy evidence</h3>
              {r.proposal.agent_run_id && <AgentTraceLoader id={r.proposal.agent_run_id} />}
              {r.citations.map((c) => (
                <blockquote key={c.section}>
                  <strong>
                    {c.document_id} / {c.section} / revision {c.source_revision}
                  </strong>
                  <p>{c.excerpt}</p>
                </blockquote>
              ))}
              {r.simulation_result && (
                <div className="success-box">
                  <h3>Simulated outcome</h3>
                  {r.simulation_result.mode === "plan_only" ? (
                    <p>{r.simulation_result.message}</p>
                  ) : (
                    <p>
                      Snapshot score: {r.simulation_result.before_score}%
                      projected {r.simulation_result.projected_score}%.
                      Historical results unchanged.
                    </p>
                  )}
                </div>
              )}
              <h3>Audit history</h3>
              <ol className="audit">
                {r.audit.map((a) => (
                  <li key={a.id}>
                    <strong>{label(a.action)}</strong>
                    <small>
                      {a.username} / {new Date(a.occurred_at).toLocaleString()}
                    </small>
                    <p>{a.reason}</p>
                  </li>
                ))}
              </ol>
              {r.status === "PENDING" &&
                (user.role === "approver" && user.id !== r.requested_by ? (
                  <>
                    <label>
                      Decision reason
                      <textarea
                        value={reason}
                        onChange={(e) => setReason(e.target.value)}
                        maxLength={2000}
                      />
                    </label>
                    {error && <div className="error">{error}</div>}
                    <div className="actions">
                      <button
                        disabled={busy || !reason.trim()}
                        onClick={() => decide("reject")}
                      >
                        Reject
                      </button>
                      <button
                        className="primary"
                        disabled={busy || !reason.trim()}
                        onClick={() => decide("approve")}
                      >
                        {busy
                          ? "Saving…"
                          : r.kind === "EXCEPTION"
                            ? "Grant exception"
                            : "Approve simulation"}
                      </button>
                    </div>
                  </>
                ) : (
                  <div className="notice">
                    An independent approver must decide this request.
                  </div>
                ))}
            </>
          )}
        </Feedback>
      </section>
    </div>
  );
}

const qualityCheckLabels = {
  file_date: "Dates match the file date",
  json_array: "File contains a list of records",
  recognized_region_type: "Known regions and resource types",
  required_fields: "Required fields are present",
  row_count: "Expected number of records",
  schema_and_dates: "Valid fields and dates",
  source_checksum: "File matches its saved checksum",
  stable_identity: "Resource identity is unchanged across days",
  unique_identity: "No duplicate resource IDs",
};

export function Quality() {
  const [page, setPage] = useState(1),
    [passed, setPassed] = useState("");
  const state = useData("/quality?" + qs({ page, passed }));
  return (
    <>
      <Heading
        eyebrow="PIPELINE CONFIDENCE"
        title="Data quality"
      />
      <div className="filters">
        <Select
          label="Results"
          value={passed}
          onChange={(v) => {
            setPassed(v);
            setPage(1);
          }}
          values={[
            { value: "true", label: "Passed" },
            { value: "false", label: "Failed" },
          ]}
        />
      </div>
      <Feedback state={state}>
        {state.data && (
          <section className="panel table-panel">
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>File date</th>
                    <th>Check</th>
                    <th>Result</th>
                  </tr>
                </thead>
                <tbody>
                  {state.data.items.map((r) => (
                    <tr key={r.id}>
                      <td>{r.snapshot_date}</td>
                      <td>{qualityCheckLabels[r.check_name] || label(r.check_name)}</td>
                      <td>
                        <Pill value={r.passed ? "PASS" : "FAIL"} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!state.data.total && (
              <div className="state">
                No quality results match these filters.
              </div>
            )}
            <Pager data={state.data} page={page} setPage={setPage} />
          </section>
        )}
      </Feedback>
    </>
  );
}

export function PolicyChat() {
  const [question, setQuestion] = useState("");
  const [documentId, setDocumentId] = useState("");
  const [response, setResponse] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setResponse(null);
    try {
      setResponse(await api("/chat", { method: "POST", body: JSON.stringify({ question: question.trim(), document_id: documentId || null }) }));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  return <>
    <Heading title="Ask the policy" />
    <section className="panel policy-chat-panel">
      <form onSubmit={submit}>
        <Select label="Document" value={documentId} onChange={setDocumentId} values={["tagging", "governance", "exceptions"]} />
        <label>Question<textarea required minLength={3} maxLength={500} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Why does a bucket need encryption?" /></label>
        <button className="primary" disabled={busy || question.trim().length < 3}>{busy ? "Searching policies…" : "Ask"}</button>
      </form>
      {error && <div className="error" role="alert">{error}</div>}
      {response && <div className="policy-chat-result" aria-live="polite"><h2>{response.supported ? "Policy answer" : "No supported answer"}</h2><p style={{whiteSpace:"pre-wrap"}}>{response.answer}</p>{response.citations.map((c) => <blockquote key={c.document_id + c.section}><strong>{c.document_id} / {c.section} / revision {c.source_revision}</strong><p>{c.excerpt}</p></blockquote>)}</div>}
    </section>
  </>;
}
