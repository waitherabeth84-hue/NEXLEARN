from flask import Blueprint, render_template, request, redirect
from database import get_connection
from utils.ai.profile_builder import create_profile
from utils.ai_memory import save_memory

auth = Blueprint("auth", __name__)


# ==========================================
# REGISTER
# ==========================================
@auth.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        fullname = request.form["fullname"]
        email = request.form["email"]
        password = request.form["password"]

        curriculum = request.form["curriculum"]
        grade_level = request.form["grade_level"]
        school = request.form["school"]

        conn = get_connection()
        cursor = conn.cursor()

        # Create Student
        cursor.execute(
            """
            INSERT INTO students(
                fullname,
                email,
                password,
                curriculum,
                grade_level,
                school
            )
            VALUES(?,?,?,?,?,?)
            """,
            (
                fullname,
                email,
                password,
                curriculum,
                grade_level,
                school
            )
        )

        conn.commit()

        # Get Student ID
        student_id = cursor.lastrowid

        # Build AI Profile
        create_profile(student_id)

        # Save AI Memory
        save_memory(
            student_id,
            "Registration",
            "Student Registered",
            f"{fullname} joined NexLearn."
        )

        conn.close()

        return redirect("/login")

    return render_template("register.html")


# ==========================================
# LOGIN
# ==========================================
@auth.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT *
            FROM students
            WHERE email=?
            AND password=?
            """,
            (email, password)
        )

        user = cursor.fetchone()

        if user:

            # Daily Login XP
            cursor.execute(
                """
                UPDATE students
                SET xp = xp + 10
                WHERE id = ?
                """,
                (user["id"],)
            )

            # Store Current User
            cursor.execute("DELETE FROM current_user")

            cursor.execute(
                """
                INSERT INTO current_user(
                    id,
                    student_id
                )
                VALUES(1,?)
                """,
                (user["id"],)
            )

            conn.commit()

            # Save Login Memory
            save_memory(
                user["id"],
                "Login",
                "Student Login",
                "Logged into NexLearn."
            )

            conn.close()

            return redirect("/dashboard")

        conn.close()

        return "Invalid Email or Password"

    return render_template("login.html")