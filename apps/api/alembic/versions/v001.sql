CREATE TABLE hotels(id TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE users(id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE sessions(id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users, csrf TEXT NOT NULL, expires TEXT NOT NULL);
CREATE TABLE tools(name TEXT PRIMARY KEY, risk TEXT NOT NULL);
CREATE TABLE hotel_memberships(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    user_id TEXT NOT NULL REFERENCES users, role TEXT NOT NULL CHECK(role IN ('platform_admin','hotel_admin','operator','viewer')), UNIQUE(hotel_id,user_id),
    UNIQUE(hotel_id,id)
);
CREATE INDEX hotel_memberships_by_date ON hotel_memberships(hotel_id,created_at);
CREATE TABLE policies(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    stopped INTEGER DEFAULT 0, learning TEXT DEFAULT 'running', next_cycle TEXT, fee INTEGER DEFAULT 30 CHECK(fee BETWEEN 0 AND 500), assisted INTEGER DEFAULT 0, UNIQUE(hotel_id),
    UNIQUE(hotel_id,id)
);
CREATE INDEX policies_by_date ON policies(hotel_id,created_at);
CREATE TABLE agents(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    name TEXT NOT NULL, code TEXT NOT NULL, goal TEXT NOT NULL, enabled INTEGER NOT NULL, implemented INTEGER NOT NULL, autonomy INTEGER CHECK(autonomy BETWEEN 0 AND 4), instructions TEXT NOT NULL, UNIQUE(hotel_id,code),
    UNIQUE(hotel_id,id)
);
CREATE INDEX agents_by_date ON agents(hotel_id,created_at);
CREATE TABLE agent_tool_permissions(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    agent_id TEXT NOT NULL, tool TEXT NOT NULL REFERENCES tools(name), UNIQUE(hotel_id,agent_id,tool),
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,agent_id) REFERENCES agents(hotel_id,id)
);
CREATE INDEX agent_tool_permissions_by_date ON agent_tool_permissions(hotel_id,created_at);
CREATE TABLE skills(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    name TEXT NOT NULL, intent TEXT NOT NULL, agent_id TEXT NOT NULL, autonomy INTEGER CHECK(autonomy BETWEEN 0 AND 4), UNIQUE(hotel_id,intent),
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,agent_id) REFERENCES agents(hotel_id,id)
);
CREATE INDEX skills_by_date ON skills(hotel_id,created_at);
CREATE TABLE skill_versions(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    skill_id TEXT NOT NULL, version INTEGER NOT NULL, baseline INTEGER, state TEXT NOT NULL, spec TEXT NOT NULL, UNIQUE(hotel_id,skill_id,version),
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,skill_id) REFERENCES skills(hotel_id,id)
);
CREATE INDEX skill_versions_by_date ON skill_versions(hotel_id,created_at);
CREATE TABLE skill_test_cases(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    version_id TEXT NOT NULL, split TEXT NOT NULL, sample TEXT NOT NULL,
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,version_id) REFERENCES skill_versions(hotel_id,id)
);
CREATE INDEX skill_test_cases_by_date ON skill_test_cases(hotel_id,created_at);
CREATE TABLE skill_evaluations(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    version_id TEXT NOT NULL, score REAL NOT NULL, previous REAL, passed INTEGER NOT NULL, report TEXT NOT NULL,
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,version_id) REFERENCES skill_versions(hotel_id,id)
);
CREATE INDEX skill_evaluations_by_date ON skill_evaluations(hotel_id,created_at);
CREATE TABLE tasks(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    request TEXT NOT NULL, reference TEXT NOT NULL, priority INTEGER NOT NULL, state TEXT NOT NULL, agent_id TEXT, version_id TEXT, context TEXT NOT NULL, result TEXT, error TEXT, user_id TEXT NOT NULL REFERENCES users, token TEXT NOT NULL, UNIQUE(hotel_id,token),
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,agent_id) REFERENCES agents(hotel_id,id),
    FOREIGN KEY(hotel_id,version_id) REFERENCES skill_versions(hotel_id,id)
);
CREATE INDEX tasks_by_date ON tasks(hotel_id,created_at);
CREATE TABLE task_executions(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    task_id TEXT NOT NULL, stage INTEGER DEFAULT 0, checkpoint TEXT NOT NULL, started TEXT, UNIQUE(hotel_id,task_id),
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,task_id) REFERENCES tasks(hotel_id,id)
);
CREATE INDEX task_executions_by_date ON task_executions(hotel_id,created_at);
CREATE TABLE execution_steps(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    task_id TEXT NOT NULL, name TEXT NOT NULL, summary TEXT NOT NULL,
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,task_id) REFERENCES tasks(hotel_id,id)
);
CREATE INDEX execution_steps_by_date ON execution_steps(hotel_id,created_at);
CREATE TABLE tool_calls(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    task_id TEXT, tool TEXT NOT NULL REFERENCES tools(name), token TEXT NOT NULL, fingerprint TEXT NOT NULL, result TEXT NOT NULL, UNIQUE(hotel_id,token),
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,task_id) REFERENCES tasks(hotel_id,id)
);
CREATE INDEX tool_calls_by_date ON tool_calls(hotel_id,created_at);
CREATE TABLE experiences(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    task_id TEXT NOT NULL, agent_id TEXT, version_id TEXT, outcome TEXT NOT NULL, details TEXT NOT NULL, UNIQUE(hotel_id,task_id),
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,task_id) REFERENCES tasks(hotel_id,id),
    FOREIGN KEY(hotel_id,agent_id) REFERENCES agents(hotel_id,id),
    FOREIGN KEY(hotel_id,version_id) REFERENCES skill_versions(hotel_id,id)
);
CREATE INDEX experiences_by_date ON experiences(hotel_id,created_at);
CREATE TABLE memories(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    kind TEXT NOT NULL, body TEXT NOT NULL, source TEXT NOT NULL, embedding TEXT,
    UNIQUE(hotel_id,id)
);
CREATE INDEX memories_by_date ON memories(hotel_id,created_at);
CREATE TABLE demonstrations(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    goal TEXT NOT NULL, agent_id TEXT NOT NULL, skill_id TEXT, reference TEXT NOT NULL, state TEXT NOT NULL, user_id TEXT NOT NULL REFERENCES users,
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,agent_id) REFERENCES agents(hotel_id,id),
    FOREIGN KEY(hotel_id,skill_id) REFERENCES skills(hotel_id,id)
);
CREATE INDEX demonstrations_by_date ON demonstrations(hotel_id,created_at);
CREATE TABLE demonstration_steps(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    demo_id TEXT NOT NULL, action TEXT NOT NULL, reason TEXT NOT NULL, call_id TEXT NOT NULL,
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,demo_id) REFERENCES demonstrations(hotel_id,id),
    FOREIGN KEY(hotel_id,call_id) REFERENCES tool_calls(hotel_id,id)
);
CREATE INDEX demonstration_steps_by_date ON demonstration_steps(hotel_id,created_at);
CREATE TABLE feedback(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    task_id TEXT, demo_id TEXT, skill_id TEXT NOT NULL, correction TEXT NOT NULL, applied INTEGER DEFAULT 0,
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,task_id) REFERENCES tasks(hotel_id,id),
    FOREIGN KEY(hotel_id,demo_id) REFERENCES demonstrations(hotel_id,id),
    FOREIGN KEY(hotel_id,skill_id) REFERENCES skills(hotel_id,id)
);
CREATE INDEX feedback_by_date ON feedback(hotel_id,created_at);
CREATE TABLE learning_cycles(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    state TEXT NOT NULL, report TEXT,
    UNIQUE(hotel_id,id)
);
CREATE INDEX learning_cycles_by_date ON learning_cycles(hotel_id,created_at);
CREATE TABLE optimization_runs(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    version_id TEXT NOT NULL, method TEXT NOT NULL, report TEXT NOT NULL,
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,version_id) REFERENCES skill_versions(hotel_id,id)
);
CREATE INDEX optimization_runs_by_date ON optimization_runs(hotel_id,created_at);
CREATE TABLE approvals(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    task_id TEXT, version_id TEXT, state TEXT NOT NULL, reason TEXT NOT NULL, decided_by TEXT REFERENCES users, CHECK((task_id IS NULL) != (version_id IS NULL)),
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,task_id) REFERENCES tasks(hotel_id,id),
    FOREIGN KEY(hotel_id,version_id) REFERENCES skill_versions(hotel_id,id)
);
CREATE INDEX approvals_by_date ON approvals(hotel_id,created_at);
CREATE TABLE audit_logs(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    actor TEXT NOT NULL, event TEXT NOT NULL, subject TEXT NOT NULL,
    UNIQUE(hotel_id,id)
);
CREATE INDEX audit_logs_by_date ON audit_logs(hotel_id,created_at);
CREATE TABLE scheduled_jobs(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    kind TEXT NOT NULL, subject TEXT NOT NULL, priority INTEGER DEFAULT 0, state TEXT NOT NULL, due TEXT NOT NULL, attempts INTEGER DEFAULT 0, lease TEXT, error TEXT,
    UNIQUE(hotel_id,id)
);
CREATE INDEX scheduled_jobs_by_date ON scheduled_jobs(hotel_id,created_at);
CREATE TABLE integrations(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    name TEXT NOT NULL, state TEXT NOT NULL, UNIQUE(hotel_id,name),
    UNIQUE(hotel_id,id)
);
CREATE INDEX integrations_by_date ON integrations(hotel_id,created_at);
CREATE TABLE room_types(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    name TEXT NOT NULL, rate INTEGER NOT NULL CHECK(rate>=0), UNIQUE(hotel_id,name),
    UNIQUE(hotel_id,id)
);
CREATE INDEX room_types_by_date ON room_types(hotel_id,created_at);
CREATE TABLE rooms(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    number TEXT NOT NULL, type_id TEXT NOT NULL, state TEXT NOT NULL, UNIQUE(hotel_id,number),
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,type_id) REFERENCES room_types(hotel_id,id)
);
CREATE INDEX rooms_by_date ON rooms(hotel_id,created_at);
CREATE TABLE guests(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    name TEXT NOT NULL, loyal INTEGER NOT NULL,
    UNIQUE(hotel_id,id)
);
CREATE INDEX guests_by_date ON guests(hotel_id,created_at);
CREATE TABLE reservations(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    reference TEXT NOT NULL, guest_id TEXT NOT NULL, room_id TEXT NOT NULL, arrival TEXT NOT NULL, departure TEXT NOT NULL, state TEXT NOT NULL, late_hour INTEGER, CHECK(arrival<departure), UNIQUE(hotel_id,reference),
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,guest_id) REFERENCES guests(hotel_id,id),
    FOREIGN KEY(hotel_id,room_id) REFERENCES rooms(hotel_id,id)
);
CREATE INDEX reservations_by_date ON reservations(hotel_id,created_at);
CREATE TABLE guest_requests(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    reservation_id TEXT NOT NULL, body TEXT NOT NULL, state TEXT NOT NULL,
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,reservation_id) REFERENCES reservations(hotel_id,id)
);
CREATE INDEX guest_requests_by_date ON guest_requests(hotel_id,created_at);
CREATE TABLE housekeeping_tasks(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    room_id TEXT NOT NULL, body TEXT NOT NULL, state TEXT NOT NULL, scheduled TEXT NOT NULL,
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,room_id) REFERENCES rooms(hotel_id,id)
);
CREATE INDEX housekeeping_tasks_by_date ON housekeeping_tasks(hotel_id,created_at);
CREATE TABLE maintenance_tickets(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    room_id TEXT NOT NULL, body TEXT NOT NULL, state TEXT NOT NULL,
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,room_id) REFERENCES rooms(hotel_id,id)
);
CREATE INDEX maintenance_tickets_by_date ON maintenance_tickets(hotel_id,created_at);
CREATE TABLE messages(
    id TEXT PRIMARY KEY,
    hotel_id TEXT NOT NULL REFERENCES hotels(id),
    created_at TEXT NOT NULL,
    reservation_id TEXT NOT NULL, body TEXT NOT NULL, state TEXT NOT NULL,
    UNIQUE(hotel_id,id),
    FOREIGN KEY(hotel_id,reservation_id) REFERENCES reservations(hotel_id,id)
);
CREATE INDEX messages_by_date ON messages(hotel_id,created_at);

CREATE UNIQUE INDEX one_active ON skill_versions(hotel_id,skill_id) WHERE state='active';
CREATE INDEX booking ON reservations(hotel_id,room_id,arrival,departure);
CREATE INDEX queue ON scheduled_jobs(state,due,priority);
CREATE INDEX activity ON execution_steps(hotel_id,task_id);
CREATE INDEX recall ON memories(hotel_id,kind);
CREATE UNIQUE INDEX one_live_job ON scheduled_jobs(hotel_id,kind,subject) WHERE state IN ('queued','running');
CREATE UNIQUE INDEX occupied ON reservations(hotel_id,room_id) WHERE state='checked_in';
