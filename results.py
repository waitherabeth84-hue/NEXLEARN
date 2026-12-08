from flask import Blueprint, render_template

from database import get_connection

from utils.ai.exam_processor import process_exam
from utils.ai.exam_grader import grade_exam
from utils.ai.grade_calculator import calculate_grade
from utils.ai.report_generator import generate_report
from utils.ai.performance_analyzer import analyze_performance
from utils.ai.profile_builder import update_profile

import os


results = Blueprint("results", __name__)


# ==========================================================
# RESULTS
# ==========================================================

@results.route("/results")
def show_results():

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

            return "No user logged in."


        student_id = student["student_id"]


        # ==================================================
        # GET LATEST EXAM
        # ==================================================

        cursor.execute("""
            SELECT exam_name,
                   subject,
                   score
            FROM exams
            WHERE student_id = ?
            ORDER BY id DESC
            LIMIT 1
        """, (student_id,))

        latest_exam = cursor.fetchone()


        if not latest_exam:

            return "No exam found."


        exam_name = latest_exam["exam_name"]
        subject = latest_exam["subject"]


        # ==================================================
        # EXAM FILE
        # ==================================================

        exam_pdf = os.path.join(
            "uploads",
            exam_name
        )


        if not os.path.exists(exam_pdf):

            return "Exam file not found."


        # ==================================================
        # FIND MARKING SCHEME
        # ==================================================

        scheme_pdf = None


        for file in os.listdir("uploads"):

            if "MARKING" in file.upper():

                scheme_pdf = os.path.join(
                    "uploads",
                    file
                )

                break


        if scheme_pdf is None:

            return "No marking scheme found."


        # ==================================================
        # PROCESS EXAM
        # ==================================================

        questions, schemes = process_exam(
            exam_pdf,
            scheme_pdf
        )


        # ==================================================
        # GRADE EXAM
        # ==================================================

        result = grade_exam(
            student_id,
            questions,
            schemes
        )


        # ==================================================
        # CALCULATE GRADE
        # ==================================================

        grade = calculate_grade(
            result["percentage"]
        )


        # ==================================================
        # GENERATE REPORT
        # ==================================================

        report = generate_report(
            score=result["score"],
            max_score=result["max_score"],
            percentage=result["percentage"],
            grade=grade,
            feedback=result["feedback"]
        )


        report["results"] = result["results"]


        # ==================================================
        # PERFORMANCE ANALYSIS
        # ==================================================

        report["analysis"] = analyze_performance(
            result["results"]
        )


        # ==================================================
        # SAVE SCORE
        # ==================================================

        cursor.execute("""
            UPDATE exams
            SET score = ?
            WHERE student_id = ?
              AND exam_name = ?
        """, (
            result["percentage"],
            student_id,
            exam_name
        ))


        conn.commit()


        # ==================================================
        # UPDATE STUDENT PROFILE
        # ==================================================

        update_profile(
            student_id,
            subject,
            result["percentage"]
        )


        # ==================================================
        # DISPLAY RESULTS
        # ==================================================

        return render_template(
            "results.html",
            report=report
        )


    except Exception as e:

        print("Results Error:", e)

        return f"""
        <h2>NexLearn Results Error</h2>
        <p>{str(e)}</p>
        """


    finally:

        conn.close()