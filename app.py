import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
import os

app = Flask(__name__)
app.config["SECRET_KEY"] = "123456"
DATABASE = "quiz.db"

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

class User(UserMixin):
    def __init__(self, id, username, email, role):
        self.id = id
        self.username = username
        self.email = email
        self.role = role

@login_manager.user_loader
def load_user(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, email, role FROM users2 WHERE id=?", (user_id,))
    user = cursor.fetchone()
    return User(*user) if user else None

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "models", "quiz.db")

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def create_tables():
    conn = get_db()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT CHECK(role IN ('admin', 'user')) NOT NULL
        );

        CREATE TABLE IF NOT EXISTS subjects2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS chapters2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id INTEGER NOT NULL,
            chapter_name TEXT NOT NULL,
            FOREIGN KEY (subject_id) REFERENCES subjects2(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS quizzes2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chapter_id INTEGER NOT NULL,
            quiz_name TEXT NOT NULL,
            date_of_quiz TEXT NOT NULL,
            time_duration INTEGER NOT NULL,
            FOREIGN KEY (chapter_id) REFERENCES chapters2(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS questions2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER NOT NULL,
            question_statement TEXT NOT NULL,
            option1 TEXT NOT NULL,
            option2 TEXT NOT NULL,
            option3 TEXT NOT NULL,
            option4 TEXT NOT NULL,
            correct_option TEXT NOT NULL,
            FOREIGN KEY (quiz_id) REFERENCES quizzes2(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS scores2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            quiz_id INTEGER NOT NULL,
            total_score INTEGER NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users2(id),
            FOREIGN KEY (quiz_id) REFERENCES quizzes2(id)
        );
    """)
    
    conn.commit()

@app.before_request
def before_request():
    create_tables()

@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]
        if password != confirm_password:
            flash("⚠️ Passwords do not match!", "danger")
        else:
            try:
                conn = get_db()
                conn.execute("INSERT INTO users2 (username, email, password, role) VALUES (?, ?, ?, 'user')", 
                             (username, email, password))
                conn.commit()
                flash("✅ Registered successfully!", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("⚠️ Username or email already exists!", "warning")
    return render_template("register.html")

from flask import session

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cursor = conn.execute("SELECT * FROM users2 WHERE username = ? AND password = ?", (username, password))
        user = cursor.fetchone()

        if user:
            login_user(User(user["id"], user["username"], user["email"], user["role"]))

            session["user_id"] = user["id"]
            session["role"] = user["role"]

            flash("✅ Login successful!", "success")

            return redirect(url_for("admin_dashboard" if user["role"] == "admin" else "user_dashboard"))

        flash("⚠️ Invalid username or password!", "danger")

    return render_template("login.html")

# Admin Dashboard
@app.route("/admin_dashboard")
def admin_dashboard():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM subjects2")
    total_subjects = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM chapters2")
    total_chapters = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM quizzes2")
    total_quizzes = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM users2 WHERE role='user'")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT id, username, email, role FROM users2 ORDER BY id DESC LIMIT 5")
    users = cursor.fetchall()
    
    return render_template(
        "admin_dashboard.html",
        total_subjects=total_subjects,
        total_chapters=total_chapters,
        total_quizzes=total_quizzes,
        total_users=total_users,
        users=users
    )

# Manage Subjects (View Subjects)
@app.route("/manage_subjects")
def manage_subjects():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM subjects2")
    subjects = cursor.fetchall()
    return render_template("manage_subjects.html", subjects=subjects)

# Add Subject
@app.route("/add_subject", methods=["POST"])
def add_subject():
    subject_name = request.form["subject_name"].strip()
    
    if subject_name:
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO subjects2 (subject_name) VALUES (?)", (subject_name,))
            conn.commit()
            flash("✅ Subject added successfully!", "success")
        except sqlite3.IntegrityError:
            flash("⚠️ Subject already exists!", "danger")
    
    return redirect(url_for("manage_subjects"))

# Edit Subject (GET & POST)
@app.route("/edit_subject/<int:subject_id>", methods=["GET", "POST"])
def edit_subject(subject_id):
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        new_name = request.form["subject_name"].strip()
        cursor.execute("UPDATE subjects2 SET subject_name = ? WHERE id = ?", (new_name, subject_id))
        conn.commit()
        flash("✅ Subject updated successfully!", "success")
        return redirect(url_for("manage_subjects"))

    cursor.execute("SELECT * FROM subjects2 WHERE id = ?", (subject_id,))
    subject = cursor.fetchone()
    return render_template("edit_subject.html", subject=subject)

# Delete Subject
@app.route("/delete_subject/<int:subject_id>")
def delete_subject(subject_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM subjects2 WHERE id = ?", (subject_id,))
    conn.commit()
    flash("✅ Subject deleted successfully!", "success")
    return redirect(url_for("manage_subjects"))


# Manage Chapters
@app.route("/manage_chapters")
def manage_chapters():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT chapters2.id, chapters2.chapter_name, subjects2.subject_name FROM chapters2 JOIN subjects2 ON chapters2.subject_id = subjects2.id")
    chapters = cursor.fetchall()

    cursor.execute("SELECT * FROM subjects2")
    subjects = cursor.fetchall()
    
    return render_template("manage_chapters.html", chapters=chapters, subjects=subjects)


@app.route("/add_chapter", methods=["POST"])
def add_chapter():
    subject_id = request.form["subject_id"]
    chapter_name = request.form["chapter_name"]

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO chapters2 (subject_id, chapter_name) VALUES (?, ?)", (subject_id, chapter_name))
    conn.commit()

    return redirect(url_for("manage_chapters"))


@app.route("/edit_chapter/<int:chapter_id>", methods=["GET", "POST"])
def edit_chapter(chapter_id):
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        new_name = request.form["chapter_name"]
        cursor.execute("UPDATE chapters2 SET chapter_name = ? WHERE id = ?", (new_name, chapter_id))
        conn.commit()
        return redirect(url_for("manage_chapters"))

    cursor.execute("SELECT * FROM chapters2 WHERE id = ?", (chapter_id,))
    chapter = cursor.fetchone()
    
    return render_template("edit_chapter.html", chapter=chapter)


@app.route("/delete_chapter/<int:chapter_id>")
def delete_chapter(chapter_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM chapters2 WHERE id = ?", (chapter_id,))
    conn.commit()
    
    return redirect(url_for("manage_chapters"))


# Manage Quizzes
@app.route("/manage_quizzes")
def manage_quizzes():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT quizzes2.id, quizzes2.quiz_name, chapters2.chapter_name, quizzes2.date_of_quiz, quizzes2.time_duration
        FROM quizzes2
        JOIN chapters2 ON quizzes2.chapter_id = chapters2.id
    """)
    quizzes = cursor.fetchall()

    cursor.execute("""
        SELECT chapters2.id, chapters2.chapter_name, subjects2.subject_name 
        FROM chapters2 
        JOIN subjects2 ON chapters2.subject_id = subjects2.id
    """)
    chapters = cursor.fetchall()

    return render_template("manage_quizzes.html", quizzes=quizzes, chapters=chapters)


# Add a Quiz
@app.route("/add_quiz", methods=["POST"])
def add_quiz():
    chapter_id = request.form["chapter_id"]
    quiz_name = request.form["quiz_name"]
    date_of_quiz = request.form["date_of_quiz"]
    time_duration = request.form["time_duration"]

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO quizzes2 (chapter_id, quiz_name, date_of_quiz, time_duration) VALUES (?, ?, ?, ?)",
                   (chapter_id, quiz_name, date_of_quiz, time_duration))
    conn.commit()
    conn.close()
    return redirect(url_for("manage_quizzes"))

# Edit a Quiz
@app.route("/edit_quiz/<int:quiz_id>", methods=["GET", "POST"])
def edit_quiz(quiz_id):
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        new_name = request.form["quiz_name"]
        cursor.execute("UPDATE quizzes2 SET quiz_name = ? WHERE id = ?", (new_name, quiz_id))
        conn.commit()
        return redirect(url_for("manage_quizzes"))

    cursor.execute("SELECT * FROM quizzes2 WHERE id = ?", (quiz_id,))
    quiz = cursor.fetchone()
    
    return render_template("edit_quiz.html", quiz=quiz)

# Delete a Quiz
@app.route("/delete_quiz/<int:quiz_id>")
def delete_quiz(quiz_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM quizzes2 WHERE id=?", (quiz_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("manage_quizzes"))

# Manage Questions
@app.route("/manage_questions")
def manage_questions():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT id, quiz_name FROM quizzes2")
    quizzes = cursor.fetchall()

    cursor.execute("""
        SELECT q.id, quiz.quiz_name, q.question_statement, q.option1, q.option2, q.option3, q.option4, q.correct_option
        FROM questions2 q
        JOIN quizzes2 quiz ON q.quiz_id = quiz.id
    """)
    questions = cursor.fetchall()

    return render_template("manage_questions.html", quizzes=quizzes, questions=questions)


@app.route("/add_question", methods=["POST"])
def add_question():
    quiz_id = request.form["quiz_id"]
    question_statement = request.form["question_statement"]
    option1 = request.form["option1"]
    option2 = request.form["option2"]
    option3 = request.form["option3"]
    option4 = request.form["option4"]
    correct_option = request.form["correct_option"]

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO questions2 (quiz_id, question_statement, option1, option2, option3, option4, correct_option)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (quiz_id, question_statement, option1, option2, option3, option4, correct_option))
    conn.commit()

    return redirect(url_for("manage_questions"))


@app.route("/edit_question/<int:question_id>", methods=["GET", "POST"])
def edit_question(question_id):
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        question_statement = request.form["question_statement"]
        option1 = request.form["option1"]
        option2 = request.form["option2"]
        option3 = request.form["option3"]
        option4 = request.form["option4"]
        correct_option = request.form["correct_option"]

        cursor.execute("""
            UPDATE questions2
            SET question_statement=?, option1=?, option2=?, option3=?, option4=?, correct_option=?
            WHERE id=?
        """, (question_statement, option1, option2, option3, option4, correct_option, question_id))
        conn.commit()
        return redirect(url_for("manage_questions"))

    cursor.execute("SELECT * FROM questions2 WHERE id=?", (question_id,))
    question = cursor.fetchone()

    return render_template("edit_question.html", question=question)


@app.route("/delete_question/<int:question_id>")
def delete_question(question_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM questions2 WHERE id=?", (question_id,))
    conn.commit()
    return redirect(url_for("manage_questions"))

# Manage Users
@app.route("/manage_users")
def manage_users():
    conn = get_db()
    cursor = conn.cursor()

    search_query = request.args.get("search", "").strip()
    
    if search_query:
        cursor.execute("SELECT * FROM users2 WHERE username LIKE ? OR email LIKE ?", 
                       ('%' + search_query + '%', '%' + search_query + '%'))
    else:
        cursor.execute("SELECT * FROM users2")

    users = cursor.fetchall()
    return render_template("manage_users.html", users=users)

@app.route("/summary")
@login_required
def summary():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users2 WHERE role='user'")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM quizzes2")
    total_quizzes = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM subjects2")
    total_subjects = cursor.fetchone()[0]

    cursor.execute("""
        SELECT quizzes2.quiz_name, COUNT(scores2.id) AS attempts 
        FROM quizzes2
        LEFT JOIN scores2 ON quizzes2.id = scores2.quiz_id
        GROUP BY quizzes2.id
    """)
    quiz_stats = []
    for quiz in cursor.fetchall():
        quiz_name, attempts = quiz
        percentage = (attempts / total_users * 100) if total_users > 0 else 0
        quiz_stats.append({"quiz_name": quiz_name, "attempts": attempts, "percentage": round(percentage, 1)})

    cursor.execute("""
        SELECT users2.username, SUM(scores2.total_score) AS total_score
        FROM users2
        JOIN scores2 ON users2.id = scores2.user_id
        WHERE users2.role='user'
        GROUP BY users2.id
        ORDER BY total_score DESC
        LIMIT 5
    """)
    top_users = cursor.fetchall()

    conn.close()
    return render_template("summary.html", total_users=total_users, total_quizzes=total_quizzes, 
                           total_subjects=total_subjects, quiz_stats=quiz_stats, top_users=top_users)

# User Dashboard
@app.route('/user_dashboard')
@login_required
def user_dashboard():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM subjects2")
    subjects = cursor.fetchall()

    cursor.execute("""
        SELECT quizzes2.id, quizzes2.quiz_name, chapters2.chapter_name, subjects2.subject_name
        FROM quizzes2
        JOIN chapters2 ON quizzes2.chapter_id = chapters2.id
        JOIN subjects2 ON chapters2.subject_id = subjects2.id
    """)
    quizzes = cursor.fetchall()

    return render_template("user_dashboard.html", subjects=subjects, quizzes=quizzes)

@app.route("/start_quiz/<int:quiz_id>")
def start_quiz(quiz_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM quizzes2 WHERE id = ?", (quiz_id,))
    quiz = cursor.fetchone()

    if not quiz:
        flash("⚠️ Quiz not found!", "danger")
        return redirect(url_for("user_dashboard"))

    cursor.execute("SELECT * FROM questions2 WHERE quiz_id = ?", (quiz_id,))
    questions = cursor.fetchall()

    return render_template("start_quiz.html", quiz=quiz, questions=questions)

@app.route("/submit_quiz/<int:quiz_id>", methods=["POST"])
@login_required
def submit_quiz(quiz_id):
    if "user_id" not in session:
        flash("⚠️ Session expired! Please log in again.", "warning")
        return redirect(url_for("login"))

    user_id = session["user_id"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM quizzes2 WHERE id = ?", (quiz_id,))
    quiz = cursor.fetchone()

    if not quiz:
        flash("⚠️ Quiz not found!", "danger")
        return redirect(url_for("user_dashboard"))

    cursor.execute("SELECT * FROM questions2 WHERE quiz_id = ?", (quiz_id,))
    questions = cursor.fetchall()

    total_questions = len(questions)
    user_score = 0
    user_answers = {}

    print("DEBUG: Submitted Form Data ->", request.form)

    for q in questions:
        qid = str(q["id"])
        correct_option = int(q["correct_option"])

        user_answer = request.form.get(qid, "").strip()

        if user_answer.isdigit():
            user_answer = int(user_answer)
        else:
            user_answer = None

        user_answers[qid] = user_answer

        print(f"DEBUG: QID: {qid}, User Answer: {user_answer}, Correct Option: {correct_option}")

        if user_answer == correct_option:
            user_score += 1

    cursor.execute("INSERT INTO scores2 (user_id, quiz_id, total_score, timestamp) VALUES (?, ?, ?, datetime('now'))",
                   (user_id, quiz_id, user_score))
    conn.commit()

    print(f"DEBUG: Final Score: {user_score} / {total_questions}")

    return render_template("quiz_result.html", quiz=quiz, user_score=user_score, 
                           total_questions=total_questions, questions=questions, user_answers=user_answers)

@app.route("/user_scores")
@login_required
def user_scores():
    if "user_id" not in session:
        flash("⚠️ Session expired! Please log in again.", "warning")
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT quizzes2.quiz_name, scores2.total_score, scores2.timestamp 
        FROM scores2
        JOIN quizzes2 ON scores2.quiz_id = quizzes2.id
        WHERE scores2.user_id = ?
        ORDER BY scores2.timestamp DESC
    """, (session["user_id"],))

    scores = cursor.fetchall()

    return render_template("user_scores.html", scores=scores)

@app.route("/user_summary")
@login_required
def user_summary():
    if "user_id" not in session:
        flash("⚠️ Session expired! Please log in again.", "warning")
        return redirect(url_for("login"))

    user_id = session["user_id"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT quizzes2.quiz_name, scores2.total_score, 
               (SELECT COUNT(*) FROM questions2 WHERE questions2.quiz_id = quizzes2.id) AS total_questions,
               scores2.timestamp
        FROM scores2
        JOIN quizzes2 ON scores2.quiz_id = quizzes2.id
        WHERE scores2.user_id = ?
        ORDER BY scores2.timestamp DESC
    """, (user_id,))
    
    quiz_attempts = cursor.fetchall()

    scores = [q["total_score"] for q in quiz_attempts]
    best_score = max(scores) if scores else 0
    worst_score = min(scores) if scores else 0
    avg_score = round(sum(scores) / len(scores), 2) if scores else 0

    conn.close()

    return render_template("user_summary.html", quiz_attempts=quiz_attempts, 
                           best_score=best_score, worst_score=worst_score, avg_score=avg_score)

# Logout Route
@app.route("/logout")
def logout():
    session.clear()
    flash("✅ Logged out successfully.", "success")
    return redirect(url_for("login"))

# Run Flask App
if __name__ == "__main__":
    with app.app_context():
        create_tables()
    app.run(debug=True)