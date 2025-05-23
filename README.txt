Flask Quiz Platform

This is a Flask-based Quiz Platform where users can register, log in, and attempt quizzes, while the admin can manage subjects, chapters, quizzes, and questions.

Prerequisites

Ensure you have the following installed:

Python 3.x

Flask

SQLite

Installation & Setup

Clone or Download the Project Folder
Extract or navigate to the project folder in the terminal.

Create a Virtual Environment (Optional but Recommended)

python -m venv venv
source venv/bin/activate  # On macOS/Linux
venv\Scripts\activate  # On Windows

Install Dependencies

pip install -r requirements.txt

Initialize the Database
If the database is not already created, you can initialize it:

python init_db.py

(Ensure init_db.py is present and contains the necessary database schema setup.)

Run the Flask App

python app.py

The app should now be running at http://127.0.0.1:5000/

Features

User Registration & Login (Regular users can sign up and take quizzes)

Admin Panel (Admins can manage subjects, chapters, quizzes, and questions)

Quiz Taking & Scoring

SQLite Database Integration