# Quiz Master

A Flask-based quiz platform. Users register, log in and take timed quizzes; an admin manages the subjects, chapters, quizzes and questions, and can view summary statistics.

## Features

**Users**
- Register and log in
- Browse available quizzes and take them
- View quiz results, past scores and a personal summary

**Admin**
- Manage subjects, chapters, quizzes and questions (add, edit, delete)
- Search and view registered users
- Summary dashboard: totals, attempts per quiz, top scorers

## Tech Stack

- Python 3 / Flask
- Flask-Login for session handling
- SQLite (`sqlite3`)
- Jinja2 templates with Bootstrap 5 (loaded from CDN)

## Project Structure

```
quiz_master/
├── app.py              # Flask app: routes, DB setup, auth
├── config.yaml         # Reference of the app settings and DB schema
├── models/quiz.db      # SQLite database (sample data included)
├── static/styles.css   # Custom styles
├── templates/          # Jinja2 templates (admin and user pages)
├── Project Report.pdf  # Project report
└── README.txt          # Original setup notes
```

## Data Model

| Table        | Purpose                                              |
|--------------|------------------------------------------------------|
| `users2`     | Accounts (`admin` or `user` role)                    |
| `subjects2`  | Quiz subjects                                        |
| `chapters2`  | Chapters, each belonging to a subject                |
| `quizzes2`   | Quizzes, each belonging to a chapter (date, duration)|
| `questions2` | Four-option questions with the correct option        |
| `scores2`    | A user's score for a quiz attempt                    |

The tables are created automatically on startup if they don't exist.

## Getting Started

### Prerequisites

- Python 3.8+

### Installation

```bash
git clone https://github.com/Gyan0205/quiz_master.git
cd quiz_master

# optional: create a virtual environment
python -m venv venv
source venv/bin/activate      # macOS/Linux
venv\Scripts\activate         # Windows

pip install flask flask-login
```

### Run

```bash
python app.py
```

Open <http://127.0.0.1:5000/>. You'll land on the login page.

### Accounts

The bundled `models/quiz.db` already contains an `admin` account and some sample users. If you start with a fresh database, register a user through the UI and then set their `role` to `admin` directly in the `users2` table.

## Security Notes

This is a learning project and is **not production-ready**:

- Passwords are stored and compared in plain text.
- The secret key is hard-coded in `app.py`.
- The app runs with `debug=True`.

Hash passwords (e.g. `werkzeug.security`), load the secret key from the environment and disable debug mode before any real deployment.

## Documentation

See [Project Report.pdf](Project%20Report.pdf) for the full project report.
