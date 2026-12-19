
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
app.config["DATABASE"] = Path(__file__).with_name("tasks.sqlite3")
CORS(app, origins=["http://localhost:5173"])

INITIAL_TASKS = (
    ("Learn Flask", 0),
    ("Learn React", 0),
    ("Connect Frontend and Backend", 0),
)


def get_db():
    db = sqlite3.connect(app.config["DATABASE"])
    db.row_factory = sqlite3.Row
    return db


def init_db():
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)

    with closing(get_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS app_metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )

        seeded = db.execute(
            "SELECT 1 FROM app_metadata WHERE key = 'starter_tasks_seeded'"
        ).fetchone()
        if seeded is None:
            db.executemany(
                "INSERT INTO tasks (title, completed) VALUES (?, ?)",
                INITIAL_TASKS,
            )
            db.execute(
                "INSERT INTO app_metadata (key, value) VALUES (?, ?)",
                ("starter_tasks_seeded", "true"),
            )


def serialize_task(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "completed": bool(row["completed"]),
    }


def database_is_initialized():
    with closing(get_db()) as db:
        return (
            db.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'tasks'"
            ).fetchone()
            is not None
        )


init_db()


@app.before_request
def ensure_database_initialized():
    if not database_is_initialized():
        init_db()


@app.route("/")
def home():
    return jsonify({"message": "Welcome to My Project Learning API!"})


# GET: Fetch all tasks
@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    with closing(get_db()) as db:
        rows = db.execute("SELECT id, title, completed FROM tasks ORDER BY id").fetchall()
    return jsonify([serialize_task(row) for row in rows])


# POST: Create a new task
@app.route("/api/tasks", methods=["POST"])
def add_task():
    data = request.get_json()

    if not isinstance(data, dict) or not data.get("title"):
        return jsonify({"error": "Task title is required"}), 400
    if not isinstance(data["title"], str):
        return jsonify({"error": "Task title must be a string"}), 400

    with closing(get_db()) as db, db:
        cursor = db.execute(
            "INSERT INTO tasks (title, completed) VALUES (?, ?)",
            (data["title"], 0),
        )
        new_task = db.execute(
            "SELECT id, title, completed FROM tasks WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()

    return jsonify(serialize_task(new_task)), 201

# DELETE: Delete a task
@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    with closing(get_db()) as db, db:
        db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    return jsonify({"message": "Task deleted successfully"}), 200

# PATCH: Update a task
@app.route("/api/tasks/<int:task_id>", methods=["PATCH"])
def update_task(task_id):
    data = request.get_json()
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "No data provided"}), 400

    unsupported_fields = data.keys() - {"title", "completed"}
    if unsupported_fields:
        return jsonify({"error": "Only title and completed can be updated"}), 400

    if "title" in data and not isinstance(data["title"], str):
        return jsonify({"error": "Task title must be a string"}), 400
    if "completed" in data and not isinstance(data["completed"], bool):
        return jsonify({"error": "Task completion status must be a boolean"}), 400

    fields = []
    values = []
    if "title" in data:
        fields.append("title = ?")
        values.append(data["title"])
    if "completed" in data:
        fields.append("completed = ?")
        values.append(int(data["completed"]))

    with closing(get_db()) as db, db:
        if fields:
            values.append(task_id)
            cursor = db.execute(
                f"UPDATE tasks SET {', '.join(fields)} WHERE id = ?",
                values,
            )
            if cursor.rowcount == 0:
                return jsonify({"error": "Task not found"}), 404
        task = db.execute(
            "SELECT id, title, completed FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()

    if task is None:
        return jsonify({"error": "Task not found"}), 404
    return jsonify(serialize_task(task)), 200


if __name__ == "__main__":
    app.run(debug=True, port=5000)
