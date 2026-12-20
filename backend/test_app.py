import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import app, init_db


class TaskApiTestCase(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.original_database = app.config["DATABASE"]
        app.config["DATABASE"] = Path(self.temporary_directory.name) / "test.sqlite3"
        init_db()
        self.client = app.test_client()

    def tearDown(self):
        app.config["DATABASE"] = self.original_database
        self.temporary_directory.cleanup()

    def register(self, client, username, password="secure-pass-123"):
        return client.post(
            "/api/auth/register",
            json={"username": username, "password": password},
        )

    def test_authentication_endpoints_and_password_validation(self):
        missing_credentials = self.client.post("/api/auth/register")
        self.assertEqual(missing_credentials.status_code, 400)

        weak_password = self.register(self.client, "alice", "short")
        self.assertEqual(weak_password.status_code, 400)

        registered = self.register(self.client, "alice")
        self.assertEqual(registered.status_code, 201)
        user = registered.get_json()
        self.assertEqual(user["username"], "alice")
        self.assertNotIn("password_hash", user)
        self.assertEqual(self.client.get("/api/auth/me").get_json(), user)

        duplicate = self.register(self.client, "alice")
        self.assertEqual(duplicate.status_code, 409)

        logged_out = self.client.post("/api/auth/logout")
        self.assertEqual(logged_out.get_json(), {"message": "Logged out"})
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
        login = self.client.post(
            "/api/auth/login",
            json={"username": "alice", "password": "secure-pass-123"},
        )
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.get_json(), user)

        invalid_login = self.client.post(
            "/api/auth/login",
            json={"username": "alice", "password": "wrong-password"},
        )
        self.assertEqual(invalid_login.status_code, 401)

    def test_auth_cors_allows_credentials_from_the_frontend(self):
        response = self.client.options(
            "/api/auth/login",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
            },
        )

        self.assertEqual(
            response.headers["Access-Control-Allow-Origin"],
            "http://localhost:5173",
        )
        self.assertEqual(response.headers["Access-Control-Allow-Credentials"], "true")

    def test_all_task_routes_require_authentication(self):
        self.assertEqual(self.client.get("/api/tasks").status_code, 401)
        self.assertEqual(
            self.client.post("/api/tasks", json={"title": "Unauthenticated"}).status_code,
            401,
        )
        self.assertEqual(self.client.patch("/api/tasks/1", json={}).status_code, 401)
        self.assertEqual(self.client.delete("/api/tasks/1").status_code, 401)

    def test_tasks_are_scoped_to_the_authenticated_user(self):
        self.register(self.client, "alice")
        alice_tasks = self.client.get("/api/tasks").get_json()
        self.assertEqual(len(alice_tasks), 3)

        bob_client = app.test_client()
        self.register(bob_client, "bob")
        bob_tasks = bob_client.get("/api/tasks").get_json()
        self.assertEqual(len(bob_tasks), 3)
        self.assertTrue(
            {task["id"] for task in alice_tasks}.isdisjoint(
                task["id"] for task in bob_tasks
            )
        )

        alice_task = self.client.post(
            "/api/tasks",
            json={"title": "Alice's private task"},
        ).get_json()
        self.assertIn(
            alice_task["id"],
            {task["id"] for task in self.client.get("/api/tasks").get_json()},
        )
        self.assertNotIn(
            alice_task["id"],
            {task["id"] for task in bob_client.get("/api/tasks").get_json()},
        )

    def test_user_cannot_update_or_delete_another_users_task(self):
        self.register(self.client, "alice")
        alice_task = self.client.post(
            "/api/tasks",
            json={"title": "Alice's private task"},
        ).get_json()

        bob_client = app.test_client()
        self.register(bob_client, "bob")
        updated = bob_client.patch(
            f"/api/tasks/{alice_task['id']}",
            json={"title": "Stolen task"},
        )
        deleted = bob_client.delete(f"/api/tasks/{alice_task['id']}")

        self.assertEqual(updated.status_code, 404)
        self.assertEqual(deleted.status_code, 404)
        self.assertIn(
            alice_task["id"],
            {task["id"] for task in self.client.get("/api/tasks").get_json()},
        )

    def test_task_changes_persist_across_database_initialization(self):
        self.register(self.client, "alice")
        initial_tasks = self.client.get("/api/tasks").get_json()
        self.assertEqual(len(initial_tasks), 3)

        created = self.client.post(
            "/api/tasks",
            json={"title": "Persist this task"},
        )
        self.assertEqual(created.status_code, 201)
        task = created.get_json()

        updated = self.client.patch(
            f"/api/tasks/{task['id']}",
            json={"completed": True},
        )
        self.assertEqual(updated.status_code, 200)
        self.assertTrue(updated.get_json()["completed"])

        init_db()
        persisted_tasks = self.client.get("/api/tasks").get_json()
        persisted_task = next(item for item in persisted_tasks if item["id"] == task["id"])
        self.assertEqual(persisted_task["title"], "Persist this task")
        self.assertTrue(persisted_task["completed"])

        deleted = self.client.delete(f"/api/tasks/{task['id']}")
        self.assertEqual(deleted.status_code, 200)
        remaining_ids = {
            item["id"] for item in self.client.get("/api/tasks").get_json()
        }
        self.assertNotIn(task["id"], remaining_ids)

    def test_invalid_completion_value_is_rejected(self):
        self.register(self.client, "alice")
        task = self.client.get("/api/tasks").get_json()[0]
        response = self.client.patch(
            f"/api/tasks/{task['id']}",
            json={"completed": "true"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error"],
            "Task completion status must be a boolean",
        )

    def test_deleted_starter_tasks_are_not_reseeded(self):
        self.register(self.client, "alice")
        for task in self.client.get("/api/tasks").get_json():
            self.client.delete(f"/api/tasks/{task['id']}")

        init_db()

        self.assertEqual(self.client.get("/api/tasks").get_json(), [])

    def test_api_initializes_a_database_without_a_tasks_table(self):
        Path(app.config["DATABASE"]).unlink()

        self.register(self.client, "alice")
        response = self.client.get("/api/tasks")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()), 3)

    def test_existing_tasks_table_is_migrated_without_exposing_legacy_tasks(self):
        with sqlite3.connect(app.config["DATABASE"]) as db:
            db.execute("DROP TABLE tasks")
            db.execute(
                """
                CREATE TABLE tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            db.execute(
                "INSERT INTO tasks (title, completed) VALUES (?, ?)",
                ("Legacy task", 0),
            )

        init_db()
        self.register(self.client, "alice")
        visible_tasks = self.client.get("/api/tasks").get_json()

        self.assertEqual(len(visible_tasks), 3)
        self.assertNotIn("Legacy task", [task["title"] for task in visible_tasks])
        with sqlite3.connect(app.config["DATABASE"]) as db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(tasks)")}
            foreign_keys = db.execute("PRAGMA foreign_key_list(tasks)").fetchall()
        self.assertIn("user_id", columns)
        self.assertTrue(any(row[2] == "users" for row in foreign_keys))


if __name__ == "__main__":
    unittest.main()
