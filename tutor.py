from flask import Blueprint, render_template, request, jsonify

from utils.ai.ai_engine import ask_ai
from database import get_connection


tutor = Blueprint("tutor", __name__)


# ==========================================================
# NEXUS AI PAGE
# ==========================================================

@tutor.route("/tutor")
def ai_tutor():

    return render_template("tutor.html")


# ==========================================================
# NEXUS AI CHAT
# ==========================================================

@tutor.route("/ask-ai", methods=["POST"])
def ask_ai_route():

    data = request.get_json(silent=True) or {}

    message = data.get("prompt", "").strip()
    question_number = data.get("question_number")

    if not message:

        return jsonify({
            "reply": "Please enter a question."
        })


    conn = get_connection()

    try:

        cursor = conn.cursor()


        # ==================================================
        # GET CURRENT STUDENT
        # ==================================================

        cursor.execute("""
            SELECT student_id
            FROM current_user
            WHERE id = 1
        """)

        student = cursor.fetchone()


        if not student:

            return jsonify({
                "reply": "No logged in student."
            })


        student_id = student["student_id"]


        # ==================================================
        # GET LATEST EXAM
        # ==================================================

        cursor.execute("""
            SELECT exam_name
            FROM exams
            WHERE student_id = ?
            ORDER BY id DESC
            LIMIT 1
        """, (student_id,))

        exam = cursor.fetchone()


        if not exam:

            return jsonify({
                "reply": "No exam found."
            })


        exam_name = exam["exam_name"]


        # ==================================================
        # GET CURRENT QUESTION
        # ==================================================

        question = None


        if question_number:

            cursor.execute("""
                SELECT question_number,
                       question_text,
                       marks
                FROM questions
                WHERE exam_name = ?
                  AND question_number = ?
                LIMIT 1
            """, (
                exam_name,
                str(question_number)
            ))

            question = cursor.fetchone()


        # ==================================================
        # BUILD AI PROMPT
        # ==================================================

        if question:

            prompt = f"""
You are Nexus AI, the AI study assistant inside NexLearn.

The student is currently working on a KCSE examination.

Exam:
{exam_name}

Current Question:
{question["question_text"]}

Marks:
{question["marks"]}

Student's Request:
{message}

Instructions:

1. Help the student understand the question.
2. Give a clear explanation suitable for a KCSE student.
3. Do not invent facts.
4. Stay relevant to the question.
5. Use simple educational language.
6. If the student asks for an explanation, teach the concept.
7. If the student asks how to approach the question, give the method.
"""

        else:

            prompt = f"""
You are Nexus AI, the AI study assistant inside NexLearn.

The student is using NexLearn to study for KCSE.

Student's Request:
{message}

Give a clear educational response suitable for a KCSE student.

Do not invent information.
"""


        # ==================================================
        # ASK AI
        # ==================================================

        reply = ask_ai(prompt)


        return jsonify({
            "reply": reply
        })


    except Exception as e:

        print("Nexus AI Error:", e)

        return jsonify({
            "reply": "Nexus AI encountered an error. Please try again."
        })


    finally:

        conn.close()