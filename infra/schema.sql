CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS users (
 id bigserial PRIMARY KEY, username text UNIQUE NOT NULL, password_hash text NOT NULL,
 role text NOT NULL CHECK(role IN ('engineer','approver')), active boolean NOT NULL DEFAULT true
);
CREATE TABLE IF NOT EXISTS resources (
 resource_id text PRIMARY KEY, type text NOT NULL, account text NOT NULL, region text NOT NULL, created_at date NOT NULL
);
CREATE TABLE IF NOT EXISTS snapshots (
 id bigserial PRIMARY KEY, snapshot_date date UNIQUE NOT NULL, source_file text NOT NULL,
 checksum text NOT NULL, row_count integer NOT NULL, loaded_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS resource_snapshots (
 id bigserial PRIMARY KEY, snapshot_id bigint NOT NULL REFERENCES snapshots,
 resource_id text NOT NULL REFERENCES resources, owner text, team text, environment text,
 cost_center text, project text, data_classification text, encrypted boolean,
 public_access boolean NOT NULL, last_used date NOT NULL, tags jsonb NOT NULL,
 UNIQUE(snapshot_id,resource_id)
);
CREATE TABLE IF NOT EXISTS rules (
 code text PRIMARY KEY, title text NOT NULL, severity text NOT NULL CHECK(severity IN ('HIGH','MEDIUM','LOW')),
 section text NOT NULL, version integer NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS ruleset_history (
 id integer PRIMARY KEY CHECK(id=1), sha256 text NOT NULL
);
CREATE TABLE IF NOT EXISTS rule_results (
 id bigserial PRIMARY KEY, resource_snapshot_id bigint NOT NULL REFERENCES resource_snapshots,
 rule_code text NOT NULL REFERENCES rules, status text NOT NULL CHECK(status IN ('PASS','FAIL','NOT_APPLICABLE')),
 UNIQUE(resource_snapshot_id,rule_code)
);
CREATE TABLE IF NOT EXISTS daily_compliance (
 snapshot_id bigint REFERENCES snapshots, account text NOT NULL, team text NOT NULL, rule_code text REFERENCES rules,
 pass_count integer NOT NULL, fail_count integer NOT NULL, na_count integer NOT NULL,
 PRIMARY KEY(snapshot_id,account,team,rule_code)
);
CREATE TABLE IF NOT EXISTS quality_results (
 id bigserial PRIMARY KEY, snapshot_date date NOT NULL, check_name text NOT NULL, passed boolean NOT NULL,
 detail text NOT NULL, checked_at timestamptz NOT NULL DEFAULT now(), UNIQUE(snapshot_date,check_name)
);
CREATE TABLE IF NOT EXISTS remediations (
 id bigserial PRIMARY KEY, violation_id bigint NOT NULL REFERENCES rule_results,
 requested_by bigint NOT NULL REFERENCES users, decided_by bigint REFERENCES users,
 kind text NOT NULL CHECK(kind IN ('FIX','EXCEPTION')),
 status text NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','EXECUTED_SIMULATED','GRANTED','REJECTED')),
 proposal jsonb NOT NULL, citations jsonb NOT NULL, simulation_result jsonb, reason text,
 created_at timestamptz NOT NULL DEFAULT now(), decided_at timestamptz
);
CREATE TABLE IF NOT EXISTS exceptions (
 id bigserial PRIMARY KEY, remediation_id bigint NOT NULL UNIQUE REFERENCES remediations,
 valid_from timestamptz NOT NULL, valid_until timestamptz NOT NULL, rationale text NOT NULL,
 CHECK(valid_until>valid_from AND valid_until<=valid_from+interval '30 days')
);
CREATE TABLE IF NOT EXISTS audit_log (
 id bigserial PRIMARY KEY, remediation_id bigint NOT NULL REFERENCES remediations, actor_id bigint NOT NULL REFERENCES users,
 action text NOT NULL, reason text NOT NULL, occurred_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS policy_chunks (
 chunk_id text PRIMARY KEY, document_id text NOT NULL, section text NOT NULL,
 source_revision integer NOT NULL, content text NOT NULL, embedding_model text, embedding vector
);
CREATE TABLE IF NOT EXISTS agent_runs (
 id bigserial PRIMARY KEY, violation_id bigint REFERENCES rule_results, requested_by bigint REFERENCES users,
 status text NOT NULL, trace jsonb NOT NULL DEFAULT '[]', created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS recommendation jsonb;
ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS finished_at timestamptz;
ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS remediation_id bigint REFERENCES remediations;
CREATE INDEX IF NOT EXISTS ix_rs_snapshot ON resource_snapshots(snapshot_id,team);
CREATE INDEX IF NOT EXISTS ix_rs_owner_history ON resource_snapshots(resource_id,snapshot_id) WHERE owner IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_results_rule_status ON rule_results(rule_code,status);
CREATE INDEX IF NOT EXISTS ix_results_fail ON rule_results(resource_snapshot_id) WHERE status='FAIL';
CREATE INDEX IF NOT EXISTS ix_resources_filter ON resources(account,type,region);
CREATE INDEX IF NOT EXISTS ix_remediation_status ON remediations(status,created_at);
CREATE INDEX IF NOT EXISTS ix_exception_expiry ON exceptions(valid_until);
CREATE INDEX IF NOT EXISTS ix_audit_remediation ON audit_log(remediation_id);

