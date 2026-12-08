from flask import Blueprint, request, redirect, jsonify
from database import get_connection


answer = Blueprint("answer", __name__)


# ==========================================
# SAVE ANSWER
# ==========================================

@answer.route("/save_answer", methods=["POST"])
def save_answer():

    student_id = request.form.get("student_id")
    exam_name = request.form.get("exam_name")
    question_number = request.form.get("question_number")
    student_answer = request.form.get("answer", "")

    # ------------------------------------------
    # Validate required information
    # ------------------------------------------

    if not student_id or not exam_name or not question_number:

        return jsonify({
            "status": "error",
            "message": "Missing answer information."
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:

        # --------------------------------------
        # Check existing answer
        # --------------------------------------

        cursor.execute(
            """
            SELECT id
            FROM answers
            WHERE student_id = ?
              AND exam_name = ?
              AND question_number = ?
            """,
            (
                student_id,
                exam_name,
                question_number
            )
        )

        existing = cursor.fetchone()

        # --------------------------------------
        # Update existing answer
        # --------------------------------------

        if existing:

            cursor.execute(
                """
                UPDATE answers
                SET answer = ?
                WHERE id = ?
                """,
                (
                    student_answer,
                    existing["id"]
                )
            )

        # --------------------------------------
        # Create new answer
        # --------------------------------------

        else:

            cursor.execute(
                """
                INSERT INTO answers (
                    student_id,
                    exam_name,
                    question_number,
                    answer
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    student_id,
                    exam_name,
                    question_number,
                    student_answer
                )
            )

        conn.commit()

        # --------------------------------------
        # Success
        # --------------------------------------

        return jsonify({
            "status": "saved",
            "message": "Answer saved successfully."
        })

    except Exception as e:

        conn.rollback()

        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

    finally:

        conn.close()