learning team leadership for hackathons.

## Backend task storage

The Flask API stores users and tasks in `backend/tasks.sqlite3`, creating or
migrating its tables on startup. Registering an account creates its own starter
tasks; all task reads and changes are restricted to the signed-in user. SQLite
is included with Python, so no additional database package is required.

Authentication uses an HTTP-only session cookie. Set the `SECRET_KEY`
environment variable to a persistent secret before deploying; the app generates
a temporary key when it is not set. The React development origin
(`http://localhost:5173`) is configured for credentialed CORS.

The auth API provides `POST /api/auth/register` and `POST /api/auth/login` with
`{"username": "...", "password": "..."}`, `POST /api/auth/logout`, and
`GET /api/auth/me`. Passwords must be at least eight characters. Protected task
endpoints return `401` when the caller is not signed in.
