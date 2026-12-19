
import { useEffect, useMemo, useState } from "react";
import "./index.css";

const API = "http://localhost:5000/api/tasks";

function App() {
  const [tasks, setTasks] = useState([]);
  const [title, setTitle] = useState("");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function fetchTasks() {
    try {
      setError("");
      const response = await fetch(API);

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
    fetchTasks();
  }, []);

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
      </header>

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

        {error && (
          <div className="error">
            {error}
            <button onClick={fetchTasks}>Retry</button>
          </div>
        )}

        {loading ? (
          <p className="empty">Loading tasks...</p>
        ) : filteredTasks.length === 0 ? (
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

    </main>
  );
}

export default App;
