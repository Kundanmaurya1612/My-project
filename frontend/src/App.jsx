
import { useEffect, useState } from "react";

const API = "http://localhost:5000/api/tasks";

function App() {
  const [tasks, setTasks] = useState([]);
  const [title, setTitle] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Fetch tasks from backend
  async function fetchTasks() {
    try {
      const response = await fetch(API);

      if (!response.ok) {
        throw new Error("Failed to fetch tasks");
      }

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

  // Create task
  async function addTask(e) {
    e.preventDefault();

    if (!title.trim()) return;

    try {
      const response = await fetch(API, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ title }),
      });

      if (!response.ok) {
        throw new Error("Could not create task");
      }

      const newTask = await response.json();

      setTasks((previous) => [...previous, newTask]);
      setTitle("");
      setError("");
    } catch (err) {
      setError(err.message);
    }
  }

  // Toggle task completion
  async function toggleTask(task) {
    try {
      const response = await fetch(`${API}/${task.id}`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          completed: !task.completed,
        }),
      });

      if (!response.ok) {
        throw new Error("Could not update task");
      }

      const updatedTask = await response.json();

      setTasks((previous) =>
        previous.map((item) =>
          item.id === task.id ? updatedTask : item
        )
      );
      setError("");
    } catch (err) {
      setError(err.message);
    }
  }

  // Delete task
  async function deleteTask(id) {
    try {
      const response = await fetch(`${API}/${id}`, {
        method: "DELETE",
      });

      if (!response.ok) {
        throw new Error("Could not delete task");
      }

      setTasks((previous) =>
        previous.filter((task) => task.id !== id)
      );
      setError("");
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main className="container">
      <h1>My Task Manager</h1>
      <p>Manage your learning journey 🚀</p>

      <form onSubmit={addTask}>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Enter a new task..."
        />
        <button type="submit">Add Task</button>
      </form>

      {error && <p className="error">{error}</p>}

      {loading ? (
        <p>Loading tasks...</p>
      ) : (
        <div className="task-list">
          {tasks.map((task) => (
            <div className="task" key={task.id}>
              <label>
                <input
                  type="checkbox"
                  checked={task.completed}
                  onChange={() => toggleTask(task)}
                />

                <span className={task.completed ? "completed" : ""}>
                  {task.title}
                </span>
              </label>

              <button onClick={() => deleteTask(task.id)}>
                Delete
              </button>
            </div>
          ))}

          {tasks.length === 0 && <p>No tasks yet!</p>}
        </div>
      )}
    </main>
  );
}

export default App;
