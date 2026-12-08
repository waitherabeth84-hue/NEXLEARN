import os
from datetime import datetime

from flask import Flask, render_template, redirect, request, jsonify
from werkzeug.utils import secure_filename

from database import init_database, get_connection

from auth import auth
from exam import exam
from answer import answer
from results import results
from tutor import tutor
from quiz import quiz

from utils.xp_system import calculate_level, xp_needed
from utils.achievements import get_achievements
from utils.daily_missions import get_daily_missions
from utils.learning_dna import generate_learning_dna
from utils.nexus_ai import get_ai_advice
from utils.study_planner import generate_study_plan
from utils.nexus_brain import get_student_context
from utils.nexus_response import build_response
from utils.ai_memory import get_chat_history, save_memory
from utils.charts import generate_progress_chart

from services.exam_pipeline import process_exam


# ==========================================
# CREATE FLASK APPLICATION
# ==========================================

app = Flask(__name__)


# ==========================================
# INITIALIZE DATABASE
# ==========================================

init_database()


# ==========================================
# REGISTER BLUEPRINTS
# ==========================================

app.register_blueprint(auth)
app.register_blueprint(exam)
app.register_blueprint(answer)
app.register_blueprint(results)
app.register_blueprint(tutor)
app.register_blueprint(quiz)
# ==========================================
# HOME
# ==========================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/dashboard")
def dashboard():

    conn = get_connection()
    cursor = conn.cursor()

    # ------------------------------------------
    # Get logged-in student
    # ------------------------------------------

    cursor.execute("""
        SELECT students.*
        FROM students
        JOIN current_user
            ON students.id = current_user.student_id
        WHERE current_user.id = 1
    """)

    student = cursor.fetchone()

    if not student:

        conn.close()

        return redirect("/login")

    student_id = student["id"]

    # ------------------------------------------
    # XP and Level
    # ------------------------------------------

    xp = student["xp"]

    level = calculate_level(xp)

    next_level = xp_needed(level)

    if next_level > 0:

        progress = min(
            100,
            int((xp / next_level) * 100)
        )

    else:

        progress = 100

    # ------------------------------------------
    # Greeting
    # ------------------------------------------

    hour = datetime.now().hour

    if hour < 12:

        greeting = "🌅 Good Morning"

    elif hour < 17:

        greeting = "☀️ Good Afternoon"

    elif hour < 21:

        greeting = "🌆 Good Evening"

    else:

        greeting = "🌙 Good Night"

    # ------------------------------------------
    # Achievements
    # ------------------------------------------

    achievements = get_achievements(student)

    # ------------------------------------------
    # Daily Missions
    # ------------------------------------------

    missions = get_daily_missions()

    # ------------------------------------------
    # Total Exams
    # ------------------------------------------

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM exams
        WHERE student_id = ?
    """, (student_id,))

    exams = cursor.fetchone()["total"]

    # ------------------------------------------
    # Average Score
    # ------------------------------------------

    cursor.execute("""
        SELECT AVG(score) AS average
        FROM exams
        WHERE student_id = ?
    """, (student_id,))

    row = cursor.fetchone()

    average = row["average"] or 0

    # ------------------------------------------
    # Exam Scores
    # ------------------------------------------

    cursor.execute("""
        SELECT score
        FROM exams
        WHERE student_id = ?
        ORDER BY id
    """, (student_id,))

    rows = cursor.fetchall()

    scores = [
        row["score"]
        for row in rows
        if row["score"] is not None
    ]

    # ------------------------------------------
    # Best Score
    # ------------------------------------------

    best_score = max(scores) if scores else 0

    # ------------------------------------------
    # Generate Progress Chart
    # ------------------------------------------

    if scores:

        generate_progress_chart(scores)

    # ------------------------------------------
    # Recent Exams
    # ------------------------------------------

    cursor.execute("""
        SELECT
            exam_name,
            subject,
            score,
            date_taken
        FROM exams
        WHERE student_id = ?
        ORDER BY id DESC
        LIMIT 5
    """, (student_id,))

    recent_exams = cursor.fetchall()

    conn.close()

    # ------------------------------------------
    # Learning DNA
    # ------------------------------------------

    dna = generate_learning_dna(student_id)

    # ------------------------------------------
    # Nexus AI Advice
    # ------------------------------------------

    ai = get_ai_advice(student_id)

    # ------------------------------------------
    # AI Chat History
    # ------------------------------------------

    chat_history = get_chat_history(student_id)

    # ------------------------------------------
    # Dashboard
    # ------------------------------------------

    return render_template(
        "dashboard.html",

        student=student,

        greeting=greeting,

        exams=exams,

        average=round(average, 1),

        best_score=best_score,

        streak=student["streak"],

        recent_exams=recent_exams,

        xp=xp,

        level=level,

        next_level=next_level,

        progress=progress,

        achievements=achievements,

        missions=missions,

        dna=dna,

        ai=ai,

        chat_history=chat_history
    )

 # ==========================================
# PROFILE
# ==========================================

@app.route("/profile")
def profile():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT students.*
        FROM students
        JOIN current_user
            ON students.id = current_user.student_id
        WHERE current_user.id = 1
    """)

    student = cursor.fetchone()

    conn.close()

    if not student:
        return redirect("/login")

    xp = student["xp"]

    level = calculate_level(xp)

    dna = generate_learning_dna(student["id"])

    return render_template(
        "profile.html",
        student=student,
        xp=xp,
        level=level,
        dna=dna
    )


# ==========================================
# STUDY PLANNER
# ==========================================

@app.route("/study-plan")
def study_plan():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT student_id
        FROM current_user
        WHERE id = 1
    """)

    user = cursor.fetchone()

    conn.close()

    if not user:
        return redirect("/login")

    plan = generate_study_plan(
        user["student_id"]
    )

    return render_template(
        "study_plan.html",
        plan=plan
    )   

# ==========================================
# NEXUS AI API
# ==========================================

@app.route("/api/nexus", methods=["POST"])
def api_nexus():

    data = request.get_json(silent=True) or {}

    action = data.get("action", "").strip()
    question = data.get("question", "").strip()
    answer = data.get("answer", "").strip()

    # ------------------------------------------
    # Get logged-in student
    # ------------------------------------------

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT student_id
        FROM current_user
        WHERE id = 1
    """)

    user = cursor.fetchone()

    conn.close()

    if not user:

        return jsonify({
            "reply": "Please log in first."
        }), 401

    student_id = user["student_id"]

    # ------------------------------------------
    # Get student context
    # ------------------------------------------

    try:

        context = get_student_context(
            student_id
        )

        prompt = f"""
You are Nexus AI, the AI study assistant
inside NexLearn.

Action:
{action}

Question:
{question}

Student Answer:
{answer}

Use the student's learning context when useful:

{context}

Give a clear and educational response
appropriate for a KCSE student.
Do not invent information.
"""

        reply = build_response(
            prompt,
            context
        )

        # --------------------------------------
        # Save conversation to AI memory
        # --------------------------------------

        save_memory(
            student_id=student_id,
            memory_type="Conversation",
            title=action or "Nexus AI",
            content=reply
        )

        return jsonify({
            "reply": reply
        })

    except Exception as e:

        return jsonify({
            "reply": f"AI Error: {str(e)}"
        }), 500 

# ==========================================
# GRADE PREDICTION
# ==========================================

@app.route("/prediction")
def prediction():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT AVG(exams.score) AS average
        FROM exams
        JOIN current_user
            ON exams.student_id = current_user.student_id
        WHERE current_user.id = 1
    """)

    row = cursor.fetchone()

    conn.close()

    average = row["average"] or 0

    # ------------------------------------------
    # Predict Grade
    # ------------------------------------------

    if average >= 80:

        predicted = "A"

    elif average >= 75:

        predicted = "A-"

    elif average >= 70:

        predicted = "B+"

    elif average >= 65:

        predicted = "B"

    elif average >= 60:

        predicted = "B-"

    elif average >= 55:

        predicted = "C+"

    elif average >= 50:

        predicted = "C"

    else:

        predicted = "Needs More Revision"

    return render_template(
        "prediction.html",
        average=round(average, 1),
        predicted=predicted
    )           

# ==========================================
# HEALTH CHECK
# ==========================================

@app.route("/ping")
def ping():

    return jsonify({
        "status": "online",
        "system": "NexLearn",
        "version": "2.0"
    })


# ==========================================
# AUTOSAVE API
# ==========================================

@app.route("/api/autosave", methods=["POST"])
def autosave():

    data = request.get_json(silent=True) or {}

    # We will connect this to the answers
    # database properly in the next refinement.

    return jsonify({
        "status": "saved"
    })


# ==========================================
# 404 ERROR
# ==========================================

@app.errorhandler(404)
def page_not_found(error):

    return render_template(
        "404.html"
    ), 404


# ==========================================
# 500 ERROR
# ==========================================

@app.errorhandler(500)
def internal_error(error):

    return render_template(
        "500.html"
    ), 500    