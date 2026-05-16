import { useEffect, useMemo, useState } from "react";

import { Analysis, Recommendation, User, api, streamUrl } from "./api";

type UserCreate = Omit<User, "id" | "created_at">;

const defaultUserForm: UserCreate = {
  name: "",
  email: "",
  age: 30,
  sex: "F",
  conditions: [],
  meds: []
};

export default function App() {
  const [users, setUsers] = useState<User[]>([]);
  const [selectedUserId, setSelectedUserId] = useState<number | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [recommendation, setRecommendation] = useState<Recommendation | null>(null);
  const [status, setStatus] = useState<string>("idle");
  const [info, setInfo] = useState<string>("");
  const [form, setForm] = useState<UserCreate>(defaultUserForm);
  const [conditionsText, setConditionsText] = useState<string>("");
  const [medsText, setMedsText] = useState<string>("");

  useEffect(() => {
    api
      .listUsers()
      .then((data) => {
        setUsers(data);
        if (data.length > 0) {
          setSelectedUserId(data[0].id);
        }
      })
      .catch(() => setUsers([]));
  }, []);

  useEffect(() => {
    if (!selectedUserId) {
      return;
    }

    setStatus("connecting");
    const source = new EventSource(streamUrl(selectedUserId));
    source.onmessage = (event) => {
      const data = JSON.parse(event.data) as Analysis;
      setAnalysis(data);
      setStatus("streaming");
    };
    source.onerror = () => {
      setStatus("disconnected");
    };

    return () => {
      source.close();
    };
  }, [selectedUserId]);

  const selectedUser = useMemo(
    () => users.find((user) => user.id === selectedUserId) || null,
    [users, selectedUserId]
  );

  const refreshRecommendation = async () => {
    if (!selectedUserId) {
      return;
    }
    try {
      const result = await api.recommendation(selectedUserId);
      setRecommendation(result);
      setInfo("Recommendation generated");
    } catch (err: any) {
      setInfo("Failed to generate recommendation: " + (err?.message || err));
    }
  };

  const sendNotification = async () => {
    if (!selectedUserId || !analysis) {
      return;
    }
    const message = `Alert for ${selectedUser?.name || "user"}: risk ${analysis.risk_score}`;
    try {
      const res = await api.notify(selectedUserId, message);
      setInfo(`Notification sent to ${res.email || 'user'}`);
    } catch (err: any) {
      setInfo("Failed to send notification: " + (err?.message || err));
    }
  };

  const parseList = (value: string) =>
    value
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);

  const createUser = async () => {
    if (!form.name || !form.email) {
      return;
    }
    const created = await api.createUser({
      ...form,
      conditions: parseList(conditionsText),
      meds: parseList(medsText)
    });
    setUsers((prev) => [...prev, created]);
    setSelectedUserId(created.id);
    setForm(defaultUserForm);
    setConditionsText("");
    setMedsText("");
  };

  const deleteUser = async () => {
    if (!selectedUserId) {
      return;
    }
    await api.deleteUser(selectedUserId);
    const remaining = users.filter((user) => user.id !== selectedUserId);
    setUsers(remaining);
    setSelectedUserId(remaining.length > 0 ? remaining[0].id : null);
  };

  return (
    <div className="page">
      <header className="hero">
        <div>
          <p className="eyebrow">Personalized Health Assistant</p>
          <h1>Real-time monitoring with microservices</h1>
          <p className="subtitle">
            Simulated wearable data, activity inference, risk scoring, and automated notifications.
          </p>
        </div>
        <div className="status">
          <span className={`dot ${status}`}></span>
          <span>Stream: {status}</span>
        </div>
      </header>

      <section className="grid">
        <div className="card">
          <h2>Users</h2>
          <select
            value={selectedUserId ?? ""}
            onChange={(event) => setSelectedUserId(Number(event.target.value))}
          >
            {users.map((user) => (
              <option key={user.id} value={user.id}>
                {user.name} ({user.email})
              </option>
            ))}
          </select>
          <button onClick={deleteUser} disabled={!selectedUserId}>
            Delete selected user
          </button>
          {selectedUser && (
            <div className="meta">
              <p>Age: {selectedUser.age}</p>
              <p>Conditions: {selectedUser.conditions.join(", ") || "none"}</p>
              <p>Meds: {selectedUser.meds.join(", ") || "none"}</p>
            </div>
          )}
        </div>

        <div className="card">
          <h2>Latest analysis</h2>
          {analysis ? (
            <div className="meta">
              <p>Activity: {analysis.activity_pred}</p>
              <p>Risk score: {analysis.risk_score}</p>
              <p>Timestamp: {analysis.ts}</p>
            </div>
          ) : (
            <p>No analysis yet.</p>
          )}
          <button onClick={sendNotification} disabled={!analysis}>
            Send alert email
          </button>
          {info && <p className="note">{info}</p>}
        </div>

        <div className="card">
          <h2>Recommendation</h2>
          {recommendation ? (
            <div className="meta">
              <p>{recommendation.message}</p>
              <p>Diet: {JSON.stringify(recommendation.diet)}</p>
              <p>Exercise: {JSON.stringify(recommendation.exercise)}</p>
            </div>
          ) : (
            <p>Generate a new recommendation.</p>
          )}
          <button onClick={refreshRecommendation} disabled={!analysis}>
            Generate recommendation
          </button>
          {info && <p className="note">{info}</p>}
        </div>

        <div className="card">
          <h2>Create user</h2>
          <div className="form">
            <input
              placeholder="Name"
              value={form.name}
              onChange={(event) => setForm({ ...form, name: event.target.value })}
            />
            <input
              placeholder="Email"
              value={form.email}
              onChange={(event) => setForm({ ...form, email: event.target.value })}
            />
            <input
              type="number"
              placeholder="Age"
              value={form.age}
              onChange={(event) => setForm({ ...form, age: Number(event.target.value) })}
            />
            <select
              value={form.sex}
              onChange={(event) => setForm({ ...form, sex: event.target.value })}
            >
              <option value="F">F</option>
              <option value="M">M</option>
              <option value="X">X</option>
            </select>
            <input
              placeholder="Conditions (comma-separated)"
              value={conditionsText}
              onChange={(event) => setConditionsText(event.target.value)}
            />
            <input
              placeholder="Medications (comma-separated)"
              value={medsText}
              onChange={(event) => setMedsText(event.target.value)}
            />
            <button onClick={createUser}>Create user</button>
          </div>
        </div>
      </section>
    </div>
  );
}
