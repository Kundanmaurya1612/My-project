
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app, origins=["http://localhost:5173"])

tasks = [
    {"id": 1, "title": "Learn Flask", "completed": False},
    {"id": 2, "title": "Learn React", "completed": False},
    {"id": 3, "title": "Connect Frontend and Backend", "completed": False}
]


@app.route("/")
def home():
    return jsonify({"message": "Welcome to My Project Learning API!"})


# GET: Fetch all tasks
@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    return jsonify(tasks)


# POST: Create a new task
@app.route("/api/tasks", methods=["POST"])
def add_task():

    data = request.get_json()

    if not data or not data.get("title"):
        return jsonify({"error": "Task title is required"}), 400

    new_task = {
        "id": max([task["id"] for task in tasks], default=0) + 1,
        "title": data["title"],
        "completed": False
    }

    tasks.append(new_task)

    return jsonify(new_task), 201

# DELETE: Delete a task
@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    global tasks
    tasks = [task for task in tasks if task["id"] != task_id]
    return jsonify({"message": "Task deleted successfully"}), 200

# PATCH: Update a task
@app.route("/api/tasks/<int:task_id>", methods=["PATCH"])
def update_task(task_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    task = next((t for t in tasks if t["id"] == task_id), None)
    if not task:
        return jsonify({"error": "Task not found"}), 404

    task.update(data)
    return jsonify(task), 200


if __name__ == "__main__":
    app.run(debug=True, port=5000)
