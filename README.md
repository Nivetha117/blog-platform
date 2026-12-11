# InkWell – Blog Platform with Comments

A responsive full-stack blogging application built using Python Flask, Flask-SQLAlchemy, HTML, CSS, JavaScript and SQLite/PostgreSQL.

## Features
- User registration, login and logout
- Secure password hashing
- Create, read, update and delete blog posts
- Author-only post editing/deletion
- Add comments to posts
- Comment author or post owner can delete comments
- RESTful JSON API for posts and comments
- Responsive layout and confirmation before destructive actions
- SQLite for local development; PostgreSQL supported for deployment

## Requirements
- Python 3.10+
- pip

## Run locally (Windows PowerShell)

```powershell
cd blog-platform
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and activate again.

## Environment variables
Set a strong `SECRET_KEY` before deployment. `DATABASE_URL` is optional locally (SQLite is used by default). For PostgreSQL, set it to the database connection URL supplied by your provider. Render may provide `postgres://`; the app normalizes that prefix.

Example PowerShell session:
```powershell
$env:SECRET_KEY = "replace-with-a-long-random-secret"
$env:DATABASE_URL = "postgresql://username:password@host:5432/database"
python app.py
```

## Deploy on Render
1. Push this project to a GitHub repository.
2. In Render, create a **Web Service** connected to that repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add environment variable `SECRET_KEY` with a long random value.
6. Add `DATABASE_URL` using a PostgreSQL database connection string.
7. Deploy and open the generated service URL.

For persistent production data, use PostgreSQL rather than the local SQLite file.

## REST API endpoints
All API responses are JSON. API write endpoints require a logged-in browser session.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/posts` | List all posts |
| GET | `/api/posts/<id>` | Get one post and its comments |
| POST | `/api/posts` | Create a post |
| PUT | `/api/posts/<id>` | Update your own post |
| DELETE | `/api/posts/<id>` | Delete your own post |
| POST | `/api/posts/<id>/comments` | Add a comment |

Example JSON for creating a post:
```json
{
  "title": "My First Blog",
  "content": "This is my first post."
}
```

## Database tables
- `user`: account details and password hash
- `post`: title, content, author and timestamps
- `comment`: comment content, author and related post

## Project structure
```text
blog-platform/
├── app.py
├── requirements.txt
├── Procfile
├── runtime.txt
├── templates/
├── static/
└── README.md
```

## Testing checklist
- Register a new account and log in.
- Create a post and confirm it appears on the home page.
- Open the post and add a comment.
- Edit and delete a post using its author account.
- Log in with another account and verify it cannot edit/delete the first user's post.
- Check `/api/posts` in the browser for JSON output.
- Log out and confirm protected actions redirect to login.

## Security and academic note
Passwords are stored as Werkzeug password hashes, not plain text. This is a learning project starter. Before production use, add CSRF protection (for example Flask-WTF), rate limiting, email verification, stronger input moderation and secure cookie settings. Set a unique secret key and use HTTPS in deployment.
