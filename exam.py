from flask import Blueprint, render_template, request, redirect

from database import get_connection
from config import UPLOAD_FOLDER, IMAGE_FOLDER

from utils.pdf_reader import (
    save_pages_as_images,
    read_pdf_pages
)

from utils.ai.question_extractor import extract_questions_ai
from utils.ai.scheme_generator import generate_marking_scheme
from utils.curriculum_detector import detect_curriculum
from utils.subject_detector import detect_subject
from utils.ai.page_classifier import is_question_page

import os


exam = Blueprint("exam", __name__)


# ==========================================================
# UPLOAD EXAM
# ==========================================================

@exam.route("/upload", methods=["POST"])
def upload():

    exam_file = request.files.get("exam")
    scheme_file = request.files.get("scheme")


    # ======================================================
    # VALIDATE EXAM
    # ======================================================

    if not exam_file or exam_file.filename == "":

        return "Please upload an exam paper."


    # ======================================================
    # CREATE DIRECTORIES
    # ======================================================

    os.makedirs(
        UPLOAD_FOLDER,
        exist_ok=True
    )

    os.makedirs(
        IMAGE_FOLDER,
        exist_ok=True
    )


    # ======================================================
    # SAVE EXAM
    # ======================================================

    exam_name = exam_file.filename

    exam_path = os.path.join(
        UPLOAD_FOLDER,
        exam_name
    )

    exam_file.save(exam_path)


    # ======================================================
    # SAVE MARKING SCHEME
    # ======================================================

    scheme_path = ""

    if scheme_file and scheme_file.filename != "":

        scheme_path = os.path.join(
            UPLOAD_FOLDER,
            scheme_file.filename
        )

        scheme_file.save(scheme_path)


    # ======================================================
    # READ PDF PAGES
    # ======================================================

    pages = read_pdf_pages(
        exam_path
    )


    # ======================================================
    # BUILD COMPLETE EXAM TEXT
    # ======================================================

    exam_text = ""

    for page in pages:

        exam_text += (
            f"\n\n--- PAGE {page['page']} ---\n"
            f"{page['text']}"
        )


    # ======================================================
    # CONVERT PDF TO IMAGES
    # ======================================================

    save_pages_as_images(
        exam_path,
        IMAGE_FOLDER
    )


    # ======================================================
    # EXTRACT QUESTIONS
    # ======================================================

    questions = []


    for page in pages:

        page_number = page["page"]
        page_text = page["text"]


        print(
            f"Checking Page {page_number}..."
        )


        # --------------------------------------------------
        # Check whether page contains questions
        # --------------------------------------------------

        if not is_question_page(page_text):

            print(
                f"Skipping Page {page_number} "
                f"(Not a question page)"
            )

            continue


        print(
            f"Extracting Questions From Page "
            f"{page_number}..."
        )


        # --------------------------------------------------
        # AI Question Extraction
        # --------------------------------------------------

        page_questions = extract_questions_ai(
            page_text
        )


        if not page_questions:

            continue


        # --------------------------------------------------
        # Add page information
        # --------------------------------------------------

        for q in page_questions:

            q["page_number"] = page_number

            q["image_path"] = (
                f"page_{page_number}.png"
            )

            questions.append(q)


    # ======================================================
    # GENERATE MARKING SCHEME IF NONE PROVIDED
    # ======================================================

    generated_scheme = None


    if not scheme_path:

        print(
            "No marking scheme uploaded."
        )

        print(
            "Generating marking scheme with AI..."
        )


        generated_scheme = generate_marking_scheme(
            questions
        )


    # ======================================================
    # DETECT CURRICULUM
    # ======================================================

    curriculum, grade_level = detect_curriculum(
        exam_text
    )


    print(
        "Curriculum:",
        curriculum
    )

    print(
        "Grade Level:",
        grade_level
    )


    # ======================================================
    # DETECT SUBJECT
    # ======================================================

    subject = detect_subject(
        exam_text
    )


    if isinstance(subject, dict):

        subject = subject.get(
            "subject",
            "Unknown"
        )


    print(
        "Subject:",
        subject
    )


    # ======================================================
    # DATABASE
    # ======================================================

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
        # REMOVE OLD QUESTIONS FOR THIS EXAM
        # ==================================================

        cursor.execute("""
            DELETE FROM questions
            WHERE exam_name = ?
        """, (
            exam_name,
        ))


        # ==================================================
        # SAVE QUESTIONS
        # ==================================================

        for q in questions:

            cursor.execute("""
                INSERT INTO questions(
                    exam_name,
                    question_number,
                    parent,
                    question_text,
                    marks,
                    page_number,
                    image_path,
                    question_type
                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (

                exam_name,

                q.get(
                    "question_number",
                    ""
                ),

                q.get(
                    "parent",
                    ""
                ),

                q.get(
                    "question_text",
                    ""
                ),

                q.get(
                    "marks"
                ),

                q.get(
                    "page_number",
                    1
                ),

                q.get(
                    "image_path",
                    ""
                ),

                q.get(
                    "question_type",
                    "main"
                )

            ))


        # ==================================================
        # DEBUG INFORMATION
        # ==================================================

        print("\n========== EXAM UPLOAD ==========")

        print(
            "Student ID:",
            student_id
        )

        print(
            "Exam:",
            exam_name
        )

        print(
            "Exam Path:",
            exam_path
        )

        print(
            "Scheme Path:",
            scheme_path
        )

        print(
            "Subject:",
            subject
        )

        print(
            "Curriculum:",
            curriculum
        )

        print(
            "Questions:",
            len(questions)
        )

        print(
            "================================\n"
        )


        # ==================================================
        # SAVE EXAM
        # ==================================================

        cursor.execute("""
            INSERT INTO exams(
                student_id,
                exam_name,
                exam_path,
                scheme_path,
                subject,
                date_taken,
                score
            )

            VALUES (
                ?,
                ?,
                ?,
                ?,
                ?,
                date('now'),
                0
            )
        """, (

            student_id,
            exam_name,
            exam_path,
            scheme_path,
            subject

        ))


        # ==================================================
        # REWARD STUDENT
        # ==================================================

        cursor.execute("""
            UPDATE students

            SET
                xp = COALESCE(xp, 0) + 50,
                coins = COALESCE(coins, 0) + 5

            WHERE id = ?
        """, (
            student_id,
        ))


        # ==================================================
        # UPDATE AI PROFILE
        # ==================================================

        cursor.execute("""
            UPDATE student_profile

            SET
                exams_marked =
                    COALESCE(exams_marked, 0) + 1,

                ai_recommendation = ?

            WHERE student_id = ?
        """, (

            f"Great job! Continue practising {subject}.",

            student_id

        ))


        # ==================================================
        # SAVE DATABASE
        # ==================================================

        conn.commit()


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()


    # ======================================================
    # OPEN EXAM WORKSPACE
    # ======================================================

    return redirect(
        "/exam/1"
    )


# ==========================================================
# VIEW EXAM
# ==========================================================

@exam.route("/exam/<int:page>")
def view_exam(page):

    # ------------------------------------------------------
    # Get available exam images
    # ------------------------------------------------------

    images = sorted(
        [
            image
            for image in os.listdir(IMAGE_FOLDER)
            if image.lower().endswith(
                (".png", ".jpg", ".jpeg")
            )
        ]
    )


    if not images:

        return "No exam uploaded."


    # ------------------------------------------------------
    # Keep page within valid range
    # ------------------------------------------------------

    page = max(
        1,
        min(
            page,
            len(images)
        )
    )


    conn = get_connection()


    try:

        cursor = conn.cursor()


        # ==================================================
        # CURRENT STUDENT
        # ==================================================

        cursor.execute("""
            SELECT student_id
            FROM current_user
            WHERE id = 1
        """)

        student = cursor.fetchone()


        if not student:

            return "No logged in student."


        student_id = student["student_id"]


        # ==================================================
        # LATEST EXAM
        # ==================================================

        cursor.execute("""
            SELECT exam_name
            FROM exams

            WHERE student_id = ?

            ORDER BY id DESC

            LIMIT 1
        """, (
            student_id,
        ))


        exam_record = cursor.fetchone()


        if not exam_record:

            return "No exam found."


        exam_name = exam_record["exam_name"]


        # ==================================================
        # LOAD QUESTIONS
        # ==================================================

        cursor.execute("""
            SELECT
                question_number,
                parent,
                question_text,
                marks,
                page_number,
                image_path,
                question_type

            FROM questions

            WHERE exam_name = ?

            ORDER BY
                page_number,
                question_number
        """, (
            exam_name,
        ))


        questions = []


        for row in cursor.fetchall():

            questions.append({

                "number":
                    row["question_number"],

                "parent":
                    row["parent"],

                "text":
                    row["question_text"],

                "marks":
                    row["marks"],

                "page":
                    row["page_number"],

                "image":
                    row["image_path"],

                "type":
                    row["question_type"]

            })


        # ==================================================
        # CURRENT PAGE ANSWER
        # ==================================================

        saved_answer = ""


        cursor.execute("""
            SELECT answer

            FROM answers

            WHERE student_id = ?
              AND exam_name = ?
              AND question_number = ?

            LIMIT 1
        """, (

            student_id,
            exam_name,
            str(page)

        ))


        answer = cursor.fetchone()


        if answer:

            saved_answer = answer["answer"]


        return render_template(

            "workspace.html",

            current_image =
                images[page - 1],

            current_page =
                page,

            total_pages =
                len(images),

            student_id =
                student_id,

            exam_name =
                exam_name,

            saved_answer =
                saved_answer,

            questions =
                questions

        )


    finally:

        conn.close()


# ==========================================================
# SAVE ANSWER
# ==========================================================

@exam.route(
    "/save-answer",
    methods=["POST"]
)
def save_answer():

    student_id = request.form.get(
        "student_id"
    )

    exam_name = request.form.get(
        "exam_name"
    )

    question_number = request.form.get(
        "question_number"
    )

    answer = request.form.get(
        "answer",
        ""
    )


    if not student_id:

        return "Missing student ID.", 400


    if not exam_name:

        return "Missing exam name.", 400


    if not question_number:

        return "Missing question number.", 400


    conn = get_connection()


    try:

        cursor = conn.cursor()


        # ==================================================
        # CHECK EXISTING ANSWER
        # ==================================================

        cursor.execute("""
            SELECT id

            FROM answers

            WHERE student_id = ?
              AND exam_name = ?
              AND question_number = ?

            LIMIT 1
        """, (

            student_id,
            exam_name,
            question_number

        ))


        existing = cursor.fetchone()


        # ==================================================
        # UPDATE ANSWER
        # ==================================================

        if existing:

            cursor.execute("""
                UPDATE answers

                SET answer = ?

                WHERE id = ?
            """, (

                answer,
                existing["id"]

            ))


        # ==================================================
        # CREATE ANSWER
        # ==================================================

        else:

            cursor.execute("""
                INSERT INTO answers(
                    student_id,
                    exam_name,
                    question_number,
                    answer
                )

                VALUES (?, ?, ?, ?)
            """, (

                student_id,
                exam_name,
                question_number,
                answer

            ))


        conn.commit()


        return "saved"


    except Exception as e:

        conn.rollback()

        print(
            "Save Answer Error:",
            e
        )

        return "Unable to save answer.", 500


    finally:

        conn.close()