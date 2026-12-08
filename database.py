import sqlite3

DATABASE = "database.db"


def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():

    conn = get_connection()
    cursor = conn.cursor()

    # ======================================================
    # STUDENTS
    # ======================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        fullname TEXT NOT NULL,

        email TEXT UNIQUE NOT NULL,

        password TEXT NOT NULL,

        curriculum TEXT DEFAULT 'KCSE',

        grade_level TEXT DEFAULT 'Form 1',

        school TEXT,

        xp INTEGER DEFAULT 0,

        level INTEGER DEFAULT 1,

        coins INTEGER DEFAULT 0,

        streak INTEGER DEFAULT 1,

        created_at TEXT DEFAULT CURRENT_TIMESTAMP

    )
    """)

    # ======================================================
    # Upgrade STUDENTS table safely
    # ======================================================
    student_columns = [

        ("xp", "INTEGER DEFAULT 0"),
        ("level", "INTEGER DEFAULT 1"),
        ("coins", "INTEGER DEFAULT 0"),
        ("streak", "INTEGER DEFAULT 1"),
        ("curriculum", "TEXT DEFAULT 'KCSE'"),
        ("grade_level", "TEXT DEFAULT 'Form 1'"),
        ("school", "TEXT")

    ]

    for column, datatype in student_columns:

        try:
            cursor.execute(
                f"ALTER TABLE students ADD COLUMN {column} {datatype}"
            )
        except sqlite3.OperationalError:
            pass

    # ======================================================
    # EXAMS
    # ======================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exams(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        student_id INTEGER,

        exam_name TEXT,

        exam_path TEXT,

        scheme_path TEXT,

        subject TEXT,

        date_taken TEXT,

        score INTEGER DEFAULT 0

    )
    """)

    # ======================================================
    # Upgrade EXAMS table safely
    # ======================================================
    exam_columns = [

        ("exam_path", "TEXT"),
        ("scheme_path", "TEXT"),
        ("subject", "TEXT"),
        ("date_taken", "TEXT"),
        ("score", "INTEGER DEFAULT 0")

    ]

    for column, datatype in exam_columns:

        try:
            cursor.execute(
                f"ALTER TABLE exams ADD COLUMN {column} {datatype}"
            )
        except sqlite3.OperationalError:
            pass

    # ======================================================
    # CURRENT USER
    # ======================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS current_user(

        id INTEGER PRIMARY KEY,

        student_id INTEGER

    )
    """)

    # ======================================================
    # ANSWERS
    # ======================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS answers(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        student_id INTEGER,

        exam_name TEXT,

        question_number INTEGER,

        answer TEXT

    )
    """)

    # ======================================================
    # QUESTIONS
    # ======================================================

    cursor.execute("DROP TABLE IF EXISTS questions")

    cursor.execute("""
    CREATE TABLE questions(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        exam_name TEXT NOT NULL,

        question_number TEXT NOT NULL,

        parent TEXT,

        question_text TEXT NOT NULL,

        marks INTEGER,

        page_number INTEGER,

        image_path TEXT,

        question_type TEXT

    )
    """)

    # ======================================================
    # RESULTS
    # ======================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS results(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        student_id INTEGER,

        exam_name TEXT,

        total_score INTEGER,

        feedback TEXT

    )
    """)

    # ======================================================
    # STUDENT PROFILE
    # ======================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_profile(

        student_id INTEGER PRIMARY KEY,

        favourite_subject TEXT DEFAULT '',

        strongest_subject TEXT DEFAULT 'Unknown',

        weakest_subject TEXT DEFAULT 'Unknown',

        predicted_grade TEXT DEFAULT 'C',

        learning_style TEXT DEFAULT 'Unknown',

        learning_speed TEXT DEFAULT 'Normal',

        confidence INTEGER DEFAULT 50,

        focus_score INTEGER DEFAULT 50,

        consistency INTEGER DEFAULT 50,

        exams_marked INTEGER DEFAULT 0,

        ai_recommendation TEXT DEFAULT
        'Upload your first exam to begin your AI journey.'

    )
    """)

    # ======================================================
    # AI MEMORY
    # ======================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ai_memory(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        student_id INTEGER,

        memory_type TEXT,

        title TEXT,

        content TEXT,

        created_at TEXT DEFAULT CURRENT_TIMESTAMP

    )
    """)

    conn.commit()
    conn.close()