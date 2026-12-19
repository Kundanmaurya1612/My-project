learning team leadership for hackathons.

## Backend task storage

The Flask API stores tasks in `backend/tasks.sqlite3`, creating the database
and its tables on startup. The original starter tasks are inserted once into a
new database; later changes persist across restarts. SQLite is included with
Python, so no additional database package is required.
