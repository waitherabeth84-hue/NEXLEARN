from flask import Blueprint, render_template, request

from utils.ai.quiz_generator import generate_quiz


quiz = Blueprint("quiz", __name__)


# ==========================================================
# QUIZ PAGE
# ==========================================================

@quiz.route("/quiz")
def quiz_page():

    return render_template(
        "quiz.html"
    )


# ==========================================================
# GENERATE QUIZ
# ==========================================================

@quiz.route("/generate-quiz", methods=["POST"])
def generate():

    topic = request.form.get("topic", "").strip()
    subject = request.form.get("subject", "").strip()
    curriculum = request.form.get("curriculum", "").strip()

    try:

        number = int(
            request.form.get("number", 5)
        )

    except ValueError:

        number = 5


    # ======================================================
    # VALIDATION
    # ======================================================

    if not topic:

        return render_template(
            "quiz.html",
            error="Please enter a topic."
        )


    if not subject:

        return render_template(
            "quiz.html",
            error="Please select a subject."
        )


    if not curriculum:

        return render_template(
            "quiz.html",
            error="Please select a curriculum."
        )


    # Keep quiz size reasonable
    number = max(1, min(number, 20))


    # ======================================================
    # GENERATE QUIZ
    # ======================================================

    try:

        generated_quiz = generate_quiz(
            topic=topic,
            curriculum=curriculum,
            subject=subject,
            number=number
        )


        return render_template(
            "quiz.html",
            quiz=generated_quiz,
            topic=topic,
            subject=subject,
            curriculum=curriculum
        )


    except Exception as e:

        print("Quiz Generation Error:", e)

        return render_template(
            "quiz.html",
            error="Nexus AI could not generate the quiz. Please try again."
        )