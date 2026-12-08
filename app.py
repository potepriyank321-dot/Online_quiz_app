from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.secret_key = 'online_quiz_secret_key'


# ---------------- DATABASE CONNECTION ----------------

def get_db_connection():

    conn = sqlite3.connect('quiz.db')

    conn.row_factory = sqlite3.Row

    return conn


# ---------------- CREATE DATABASE TABLES ----------------

def create_tables():

    conn = get_db_connection()

    cur = conn.cursor()

    # Admin Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS admin(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            password TEXT
        )
    ''')

    # Student Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS student(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT UNIQUE,
            password TEXT
        )
    ''')

    # Quiz Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS quiz(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT
        )
    ''')

    # Questions Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS questions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER,
            question TEXT,
            option1 TEXT,
            option2 TEXT,
            option3 TEXT,
            option4 TEXT,
            answer TEXT,
            FOREIGN KEY(quiz_id) REFERENCES quiz(id)
        )
    ''')

    # Result Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS result(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            quiz_id INTEGER,
            total_marks INTEGER,
            obtained_marks INTEGER
        )
    ''')

    # Default Admin
    cur.execute("SELECT * FROM admin WHERE username=?", ('admin',))

    admin = cur.fetchone()

    if admin is None:

        password = generate_password_hash('admin123')

        cur.execute('''
            INSERT INTO admin(username,password)
            VALUES(?,?)
        ''', ('admin', password))

    conn.commit()

    conn.close()


# ---------------- HOME PAGE ----------------

@app.route('/')
def home():

    return render_template('home.html')


# ---------------- REGISTER PAGE ----------------

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']

        email = request.form['email']

        password = generate_password_hash(request.form['password'])

        conn = get_db_connection()

        try:

            conn.execute('''
                INSERT INTO student(name,email,password)
                VALUES(?,?,?)
            ''', (name, email, password))

            conn.commit()

            flash('Registration Successful!', 'success')

            return redirect(url_for('login'))

        except sqlite3.IntegrityError:

            flash('Email already registered!', 'danger')

        finally:

            conn.close()

    return render_template('register.html')


# ---------------- LOGIN PAGE ----------------


@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()

        student = conn.execute('''
            SELECT * FROM student WHERE email=?
        ''', (email,)).fetchone()

        conn.close()

        if student and check_password_hash(student['password'], password):

            session['student_id'] = student['id']
            session['student_name'] = student['name']

            return redirect(url_for('student_dashboard'))

        flash('Invalid Email or Password!', 'danger')

    return render_template('login.html')

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()

        admin = conn.execute('''
            SELECT * FROM admin WHERE username=?
        ''', (username,)).fetchone()

        conn.close()

        if admin and check_password_hash(admin['password'], password):

            session['admin'] = admin['username']

            return redirect(url_for('admin_dashboard'))

        flash('Invalid Username or Password!', 'danger')

    return render_template('admin_login.html')

# ---------------- ADMIN DASHBOARD ----------------

@app.route('/admin_dashboard')
def admin_dashboard():

    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    # Total Students
    total_students = conn.execute(
        'SELECT COUNT(*) FROM student'
    ).fetchone()[0]

    # Fetch Student Details
    students = conn.execute(
        'SELECT id, name, email FROM student'
    ).fetchall()

    # Total Quizzes
    total_quizzes = conn.execute(
        'SELECT COUNT(*) FROM quiz'
    ).fetchone()[0]

    # Total Questions
    total_questions = conn.execute(
        'SELECT COUNT(*) FROM questions'
    ).fetchone()[0]

    # Fetch Available Quizzes
    quizzes = conn.execute(
        'SELECT * FROM quiz'
    ).fetchall()

    conn.close()

    return render_template(
        'admin_dashboard.html',
        total_students=total_students,
        students=students,
        total_quizzes=total_quizzes,
        total_questions=total_questions,
        quizzes=quizzes
    )

############DELETE STUDENT INFO ###############33

@app.route('/delete_student/<int:id>', methods=['POST'])
def delete_student(id):

    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    # Delete student results first
    conn.execute(
        'DELETE FROM result WHERE student_id=?',
        (id,)
    )

    # Delete student
    conn.execute(
        'DELETE FROM student WHERE id=?',
        (id,)
    )

    conn.commit()
    conn.close()

    flash('Student Deleted Successfully!', 'success')

    return redirect(url_for('admin_dashboard'))

# ---------------- ADD QUIZ ----------------

@app.route('/add_quiz', methods=['GET', 'POST'])
def add_quiz():

    if 'admin' not in session:

        return redirect(url_for('admin_login'))

    if request.method == 'POST':

        title = request.form['title']

        description = request.form['description']

        conn = get_db_connection()

        conn.execute('''
            INSERT INTO quiz(title,description)
            VALUES(?,?)
        ''', (title, description))

        conn.commit()

        conn.close()

        flash('Quiz Added Successfully!', 'success')

        return redirect(url_for('admin_dashboard'))

    return render_template('add_quiz.html')


# ---------------- ADD QUESTION ----------------

@app.route('/add_question', methods=['GET', 'POST'])
def add_question():

    if 'admin' not in session:

        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    quizzes = conn.execute(
        'SELECT * FROM quiz'
    ).fetchall()

    if request.method == 'POST':

        quiz_id = request.form['quiz_id']

        question = request.form['question']

        option1 = request.form['option1']

        option2 = request.form['option2']

        option3 = request.form['option3']

        option4 = request.form['option4']

        answer = request.form['answer']

        if answer not in ['1', '2', '3', '4']:

            conn.close()

            flash('Select a valid correct answer!', 'danger')

            return redirect(url_for('add_question'))

        conn.execute('''INSERT INTO questions(quiz_id,question,option1,option2,option3,option4,answer)VALUES(?,?,?,?,?,?,?)''', (quiz_id,question,option1,
            option2,
            option3,
            option4,
            answer
        ))

        conn.commit()

        conn.close()

        flash('Question Added Successfully!', 'success')

        return redirect(url_for('view_question'))

    conn.close()

    return render_template('add_question.html',quizzes=quizzes)


# ---------------- VIEW QUESTIONS ----------------

@app.route('/view_question')
def view_question():

    if 'admin' not in session:

        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    questions = conn.execute('''
        SELECT questions.*, quiz.title
        FROM questions
        JOIN quiz ON questions.quiz_id = quiz.id
    ''').fetchall()

    conn.close()

    return render_template(
        'view_question.html',
        questions=questions
    )


# ---------------- EDIT QUESTION ----------------

@app.route('/edit_question/<int:id>', methods=['GET', 'POST'])
def edit_question(id):

    if 'admin' not in session:

        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    question = conn.execute('''
        SELECT * FROM questions WHERE id=?
    ''', (id,)).fetchone()

    if question is None:

        conn.close()

        return redirect(url_for('view_question'))

    quizzes = conn.execute(
        'SELECT * FROM quiz'
    ).fetchall()

    if request.method == 'POST':

        quiz_id = request.form['quiz_id']

        question_text = request.form['question']

        option1 = request.form['option1']

        option2 = request.form['option2']

        option3 = request.form['option3']

        option4 = request.form['option4']

        answer = request.form['answer']

        if answer not in ['1', '2', '3', '4']:

            conn.close()

            flash('Select a valid correct answer!', 'danger')

            return redirect(url_for('edit_question', id=id))

        conn.execute('''
            UPDATE questions
            SET quiz_id=?,
                question=?,
                option1=?,
                option2=?,
                option3=?,
                option4=?,
                answer=?
            WHERE id=?
        ''', (
            quiz_id,
            question_text,
            option1,
            option2,
            option3,
            option4,
            answer,
            id
        ))

        conn.commit()

        conn.close()

        flash('Question Updated Successfully!', 'success')

        return redirect(url_for('view_question'))

    conn.close()

    return render_template(
        'edit_question.html',
        question=question,
        quizzes=quizzes
    )


# ---------------- DELETE QUESTION ----------------

@app.route('/delete_question/<int:id>', methods=['POST'])
def delete_question(id):

    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    conn.execute(
        'DELETE FROM questions WHERE id=?',
        (id,)
    )

    conn.commit()
    conn.close()

    flash('Question Deleted Successfully!', 'success')

    return redirect(url_for('view_question'))


# ---------------- STUDENT DASHBOARD ----------------

@app.route('/student_dashboard')
def student_dashboard():

    if 'student_id' not in session:

        return redirect(url_for('login'))

    conn = get_db_connection()

    quizzes = conn.execute(
        'SELECT * FROM quiz'
    ).fetchall()

    conn.close()

    return render_template(
        'student_dashboard.html',
        quizzes=quizzes
    )


# ---------------- ATTEMPT QUIZ ----------------

@app.route('/attempt_quiz/<int:quiz_id>', methods=['GET', 'POST'])
def attempt_quiz(quiz_id):

    if 'student_id' not in session:

        return redirect(url_for('login'))

    conn = get_db_connection()

    quiz = conn.execute('''
        SELECT * FROM quiz WHERE id=?
    ''', (quiz_id,)).fetchone()

    if quiz is None:

        conn.close()

        return redirect(url_for('student_dashboard'))

    questions = conn.execute('''
        SELECT * FROM questions WHERE quiz_id=?
    ''', (quiz_id,)).fetchall()

    if request.method == 'POST':

        total = len(questions)

        score = 0

        if total == 0:

            conn.close()

            flash('This quiz has no questions!', 'warning')

            return redirect(url_for('student_dashboard'))

        for question in questions:

            selected_answer = request.form.get(
                'answer_' + str(question['id'])
            )

            if selected_answer == question['answer']:

                score += 1

        # Save Result
        conn.execute('''
            INSERT INTO result
            (student_id,quiz_id,total_marks,obtained_marks)
            VALUES(?,?,?,?)
        ''', (
            session['student_id'],
            quiz_id,
            total,
            score
        ))

        result_id = conn.execute(
            'SELECT last_insert_rowid()'
        ).fetchone()[0]

        conn.commit()

        conn.close()

        return redirect(
            url_for('result', result_id=result_id)
        )

    conn.close()

    return render_template('attempt_quiz.html',quiz=quiz,questions=questions)


# ---------------- QUIZ RESULT ----------------

@app.route('/result/<int:result_id>')
def result(result_id):

    if 'student_id' not in session:

        return redirect(url_for('login'))

    conn = get_db_connection()

    result_data = conn.execute('''
        SELECT * FROM result
        WHERE id=? AND student_id=?
    ''', (
        result_id,
        session['student_id']
    )).fetchone()

    if result_data is None:

        conn.close()

        return redirect(url_for('student_dashboard'))

    quiz = conn.execute('''
        SELECT * FROM quiz WHERE id=?
    ''', (result_data['quiz_id'],)).fetchone()

    total = result_data['total_marks']

    score = result_data['obtained_marks']

    percentage = (score / total) * 100 if total > 0 else 0

    conn.close()

    return render_template(
        'result.html',
        quiz=quiz,
        total=total,
        score=score,
        percentage=round(percentage, 2)
    )


# ---------------- LOGOUT ----------------

@app.route('/logout')
def logout():

    session.clear()

    return redirect(url_for('home'))


# ---------------- RUN APPLICATION ----------------

if __name__ == '__main__':

    create_tables()

    app.run(debug=True)