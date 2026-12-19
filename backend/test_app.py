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

    def test_task_changes_persist_across_database_initialization(self):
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
        response = self.client.patch("/api/tasks/1", json={"completed": "true"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error"],
            "Task completion status must be a boolean",
        )

    def test_deleted_starter_tasks_are_not_reseeded(self):
        for task in self.client.get("/api/tasks").get_json():
            self.client.delete(f"/api/tasks/{task['id']}")

        init_db()

        self.assertEqual(self.client.get("/api/tasks").get_json(), [])

    def test_api_initializes_a_database_without_a_tasks_table(self):
        Path(app.config["DATABASE"]).unlink()

        response = self.client.get("/api/tasks")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()), 3)


if __name__ == "__main__":
    unittest.main()
