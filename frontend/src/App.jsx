
import { useEffect, useMemo, useState } from "react";
import "./index.css";

const API = "http://localhost:5000/api/tasks";
const AUTH_API = "http://localhost:5000/api/auth";

function App() {
  const [tasks, setTasks] = useState([]);
  const [user, setUser] = useState(null);
  const [authMode, setAuthMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [authSubmitting, setAuthSubmitting] = useState(false);
  const [title, setTitle] = useState("");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function fetchTasks() {
    try {
      setError("");
      const response = await fetch(API, { credentials: "include" });

      if (response.status === 401) {
        setUser(null);
        setTasks([]);
        return;
      }
      if (!response.ok) throw new Error("Failed to load tasks");

      const data = await response.json();
      setTasks(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    async function restoreSession() {
      try {
        const response = await fetch(`${AUTH_API}/me`, {
          credentials: "include",
        });
        if (response.status === 401) return;
        if (!response.ok) throw new Error("Failed to restore session");

        setUser(await response.json());
        await fetchTasks();
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    restoreSession();
  }, []);

  async function submitAuth(e) {
    e.preventDefault();

    try {
      setAuthSubmitting(true);
      setError("");
      const action = authMode === "register" ? "register" : "login";
      const response = await fetch(`${AUTH_API}/${action}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ username, password }),
      });
      const result = await response.json();

      if (!response.ok) throw new Error(result.error || "Authentication failed");

      setUser(result);
      setPassword("");
      await fetchTasks();
    } catch (err) {
      setError(err.message);
    } finally {
      setAuthSubmitting(false);
      setLoading(false);
    }
  }

  async function logout() {
    try {
      const response = await fetch(`${AUTH_API}/logout`, {
        method: "POST",
        credentials: "include",
      });
      if (!response.ok) throw new Error("Failed to log out");
      setUser(null);
      setTasks([]);
    } catch (err) {
      setError(err.message);
    }
  }

  // Statistics
  const completed = tasks.filter(task => task.completed).length;
  const pending = tasks.length - completed;

  // Search and filter
  const filteredTasks = useMemo(() => {
    return tasks.filter(task => {
      const matchesSearch = task.title
        .toLowerCase()
        .includes(search.toLowerCase());

      const matchesFilter =
        filter === "all" ||
        (filter === "completed" && task.completed) ||
        (filter === "pending" && !task.completed);

      return matchesSearch && matchesFilter;
    });
  }, [tasks, search, filter]);

  // Create task
  async function addTask(e) {
    e.preventDefault();

    if (!title.trim()) return;

    try {
      setSaving(true);
      setError("");

      const response = await fetch(API, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ title: title.trim() }),
      });

      if (!response.ok) throw new Error("Could not create task");

      const newTask = await response.json();

      setTasks(previous => [...previous, newTask]);
      setTitle("");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  // Update task
  async function toggleTask(task) {
    try {
      setError("");

      const response = await fetch(`${API}/${task.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          completed: !task.completed,
        }),
      });

      if (!response.ok) throw new Error("Could not update task");

      const updatedTask = await response.json();

      setTasks(previous =>
        previous.map(item =>
          item.id === task.id ? updatedTask : item
        )
      );
    } catch (err) {
      setError(err.message);
    }
  }

  // Delete task
  async function deleteTask(id) {
    try {
      setError("");

      const response = await fetch(`${API}/${id}`, {
        method: "DELETE",
        credentials: "include",
      });

      if (!response.ok) throw new Error("Could not delete task");

      setTasks(previous =>
        previous.filter(task => task.id !== id)
      );
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main className="container">

      <header className="header">
        <div>
          <p className="eyebrow">MY WORKSPACE</p>
          <h1>Task Manager</h1>
          <p className="subtitle">
            Stay focused. Keep making progress.
          </p>
        </div>
        {user && (
          <div className="account">
            <span>Signed in as {user.username}</span>
            <button type="button" onClick={logout}>Log out</button>
          </div>
        )}
      </header>

      {error && (
        <div className="error">
          {error}
          {user && <button onClick={fetchTasks}>Retry</button>}
        </div>
      )}

      {loading ? (
        <p className="empty">Loading your workspace...</p>
      ) : !user ? (
        <section className="auth-section">
          <h2>
            {authMode === "register" ? "Create your account" : "Welcome back"}
          </h2>
          <form className="auth-form" onSubmit={submitAuth}>
            <input
              autoComplete="username"
              value={username}
              onChange={e => setUsername(e.target.value)}
              placeholder="Username"
              required
            />
            <input
              autoComplete={
                authMode === "register" ? "new-password" : "current-password"
              }
              type="password"
              minLength={authMode === "register" ? 8 : undefined}
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="Password"
              required
            />
            <button type="submit" disabled={authSubmitting}>
              {authSubmitting
                ? "Please wait..."
                : authMode === "register"
                  ? "Create account"
                  : "Log in"}
            </button>
          </form>
          <button
            className="auth-switch"
            type="button"
            onClick={() => {
              setAuthMode(authMode === "register" ? "login" : "register");
              setError("");
            }}
          >
            {authMode === "register"
              ? "Already have an account? Log in"
              : "Need an account? Register"}
          </button>
        </section>
      ) : (
      <>
      {/* Statistics */}
      <section className="stats">
        <div className="stat-card">
          <span>Total Tasks</span>
          <h2>{tasks.length}</h2>
        </div>

        <div className="stat-card">
          <span>Completed</span>
          <h2>{completed}</h2>
        </div>

        <div className="stat-card">
          <span>Pending</span>
          <h2>{pending}</h2>
        </div>
      </section>

      {/* Add task */}
      <form className="add-form" onSubmit={addTask}>
        <input
          value={title}
          onChange={e => setTitle(e.target.value)}
          placeholder="What do you need to do?"
        />

        <button type="submit" disabled={saving || !title.trim()}>
          {saving ? "Adding..." : "+ Add Task"}
        </button>
      </form>

      {/* Search */}
      <input
        className="search"
        value={search}
        onChange={e => setSearch(e.target.value)}
        placeholder="Search your tasks..."
      />

      {/* Filters */}
      <div className="filters">
        {["all", "pending", "completed"].map(option => (
          <button
            key={option}
            className={filter === option ? "active" : "filter-btn"}
            onClick={() => setFilter(option)}
          >
            {option.charAt(0).toUpperCase() + option.slice(1)}
          </button>
        ))}
      </div>

      {/* Task list */}
      <section className="task-section">
        <h3>Your Tasks</h3>

        {filteredTasks.length === 0 ? (
          <p className="empty">No matching tasks found.</p>
        ) : (
          filteredTasks.map(task => (
            <div className="task-card" key={task.id}>
              <label className="task-info">
                <input
                  type="checkbox"
                  checked={task.completed}
                  onChange={() => toggleTask(task)}
                />

                <span className={task.completed ? "done" : ""}>
                  {task.title}
                </span>
              </label>

              <button
                className="delete-btn"
                onClick={() => deleteTask(task.id)}
              >
                Delete
              </button>
            </div>
          ))
        )}
      </section>

      <footer>
        Built with React + Flask + SQLite
      </footer>
      </>
      )}

    </main>
  );
}

export default App;
