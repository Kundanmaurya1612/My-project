
import os
import secrets
import sqlite3
from contextlib import closing
from functools import wraps
from pathlib import Path

from flask import Flask, jsonify, request, session
from flask_cors import CORS
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["DATABASE"] = Path(__file__).with_name("tasks.sqlite3")
CORS(app, origins=["http://localhost:5173"], supports_credentials=True)

INITIAL_TASKS = (
    ("Learn Flask", 0),
    ("Learn React", 0),
    ("Connect Frontend and Backend", 0),
)


def get_db():
    db = sqlite3.connect(app.config["DATABASE"])
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db():
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)

    with closing(get_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            )
            """
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                user_id INTEGER NOT NULL REFERENCES users(id)
            )
            """
        )
        task_columns = {
            row["name"] for row in db.execute("PRAGMA table_info(tasks)").fetchall()
        }
        if "user_id" not in task_columns:
            db.execute(
                "ALTER TABLE tasks ADD COLUMN user_id INTEGER REFERENCES users(id)"
            )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS app_metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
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


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required"}), 401
        return view(*args, **kwargs)

    return wrapped


def serialize_user(user):
    return {"id": user["id"], "username": user["username"]}


init_db()


@app.before_request
def ensure_database_initialized():
    if not database_is_initialized():
        init_db()


@app.route("/")
def home():
    return jsonify({"message": "Welcome to My Project Learning API!"})


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Username and password are required"}), 400

    username = data.get("username")
    password = data.get("password")
    if not isinstance(username, str) or not username.strip():
        return jsonify({"error": "Username is required"}), 400
    if not isinstance(password, str) or not password:
        return jsonify({"error": "Password is required"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    username = username.strip()
    with closing(get_db()) as db, db:
        try:
            cursor = db.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, generate_password_hash(password)),
            )
        except sqlite3.IntegrityError:
            return jsonify({"error": "Username is already taken"}), 409

        user = db.execute(
            "SELECT id, username FROM users WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        db.executemany(
            "INSERT INTO tasks (title, completed, user_id) VALUES (?, ?, ?)",
            [(title, completed, user["id"]) for title, completed in INITIAL_TASKS],
        )

    session.clear()
    session["user_id"] = user["id"]
    return jsonify(serialize_user(user)), 201


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    username = data.get("username") if isinstance(data, dict) else None
    password = data.get("password") if isinstance(data, dict) else None
    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({"error": "Invalid username or password"}), 401

    with closing(get_db()) as db:
        user = db.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()

    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid username or password"}), 401

    session.clear()
    session["user_id"] = user["id"]
    return jsonify(serialize_user(user)), 200


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"}), 200


@app.route("/api/auth/me", methods=["GET"])
def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return jsonify({"error": "Authentication required"}), 401

    with closing(get_db()) as db:
        user = db.execute(
            "SELECT id, username FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    if user is None:
        session.clear()
        return jsonify({"error": "Authentication required"}), 401
    return jsonify(serialize_user(user)), 200


# GET: Fetch all tasks
@app.route("/api/tasks", methods=["GET"])
@login_required
def get_tasks():
    with closing(get_db()) as db:
        rows = db.execute(
            "SELECT id, title, completed FROM tasks WHERE user_id = ? ORDER BY id",
            (session["user_id"],),
        ).fetchall()
    return jsonify([serialize_task(row) for row in rows])


# POST: Create a new task
@app.route("/api/tasks", methods=["POST"])
@login_required
def add_task():
    data = request.get_json()

    if not isinstance(data, dict) or not data.get("title"):
        return jsonify({"error": "Task title is required"}), 400
    if not isinstance(data["title"], str):
        return jsonify({"error": "Task title must be a string"}), 400

    with closing(get_db()) as db, db:
        cursor = db.execute(
            "INSERT INTO tasks (title, completed, user_id) VALUES (?, ?, ?)",
            (data["title"], 0, session["user_id"]),
        )
        new_task = db.execute(
            "SELECT id, title, completed FROM tasks WHERE id = ? AND user_id = ?",
            (cursor.lastrowid, session["user_id"]),
        ).fetchone()

    return jsonify(serialize_task(new_task)), 201

# DELETE: Delete a task
@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
@login_required
def delete_task(task_id):
    with closing(get_db()) as db, db:
        cursor = db.execute(
            "DELETE FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, session["user_id"]),
        )
        if cursor.rowcount == 0:
            return jsonify({"error": "Task not found"}), 404
    return jsonify({"message": "Task deleted successfully"}), 200

# PATCH: Update a task
@app.route("/api/tasks/<int:task_id>", methods=["PATCH"])
@login_required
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
            values.extend((task_id, session["user_id"]))
            cursor = db.execute(
                f"UPDATE tasks SET {', '.join(fields)} WHERE id = ? AND user_id = ?",
                values,
            )
            if cursor.rowcount == 0:
                return jsonify({"error": "Task not found"}), 404
        task = db.execute(
            "SELECT id, title, completed FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, session["user_id"]),
        ).fetchone()

    if task is None:
        return jsonify({"error": "Task not found"}), 404
    return jsonify(serialize_task(task)), 200


if __name__ == "__main__":
    app.run(debug=True, port=5000)
