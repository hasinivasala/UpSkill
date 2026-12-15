

###### QUIZ ########
@app.route('/quiz/<int:course_id>', methods=['GET', 'POST'])
def quiz(course_id):
    if 'user_email' not in session or session.get('role') != 'user':
        return redirect(url_for('login'))

    user_id = session.get('user_id')
    conn = get_db_connection()

    # Fetch course and quizzes
    course = conn.execute(
        "SELECT * FROM courses WHERE id = ?", (course_id,)
    ).fetchone()

    quizzes = conn.execute(
        "SELECT * FROM quiz WHERE course_id = ?", (course_id,)
    ).fetchall()

    if not course:
        conn.close()
        return "Course not found", 404

    score = None
    status = None

    if request.method == 'POST' and 'quiz_submission' in request.form:
        user_answers = request.form
        score = 0
        total_questions = len(quizzes)

        for quiz in quizzes:
            question_id = str(quiz["id"])
            correct_answer_key = quiz["correct_answer"].strip().upper()

            options = [
                opt.strip() for opt in quiz["options"].split(",")
            ]

            answer_mapping = {
                "A": 0, "B": 1, "C": 2, "D": 3
            }

            correct_answer_text = (
                options[answer_mapping[correct_answer_key]]
                if correct_answer_key in answer_mapping else None
            )

            user_answer = user_answers.get(question_id, '').strip()

            if correct_answer_text and user_answer.lower() == correct_answer_text.lower():
                score += int(quiz["points"])

        passing_score = total_questions * 0.5
        status = "Passed" if score >= passing_score else "Failed"

        attempt_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Insert quiz attempt
        conn.execute("""
            INSERT INTO quiz_attempt
            (course_id, user_id, attempt_date, score, status)
            VALUES (?, ?, ?, ?, ?)
        """, (course_id, user_id, attempt_date, score, status))

        conn.commit()

        # Update progress after quiz attempt
        update_user_progress(user_id, course_id, conn)

        conn.close()

        return render_template(
            "quiz.html",
            course=course,
            quizzes=quizzes,
            score=score,
            status=status
        )

    conn.close()

    return render_template(
        "quiz.html",
        course=course,
        quizzes=quizzes,
        score=score,
        status=status
    )


############### QUIZ PROGRESS CALCULATION #####
@app.route('/quiz/<int:course_id>', methods=['GET', 'POST'])
def quiz(course_id):
    if 'user_email' not in session or session.get('role') != 'user':
        return redirect(url_for('login'))

    user_id = session.get('user_id')
    conn = get_db_connection()

    # Fetch course and quizzes
    course = conn.execute(
        "SELECT * FROM courses WHERE id = ?", (course_id,)
    ).fetchone()

    quizzes = conn.execute(
        "SELECT * FROM quiz WHERE course_id = ?", (course_id,)
    ).fetchall()

    if not course:
        conn.close()
        return "Course not found", 404

    score = None
    status = None

    if request.method == 'POST' and 'quiz_submission' in request.form:
        user_answers = request.form
        score = 0
        total_questions = len(quizzes)

        for quiz in quizzes:
            question_id = str(quiz["id"])
            correct_answer_key = quiz["correct_answer"].strip().upper()

            options = [
                opt.strip() for opt in quiz["options"].split(",")
            ]

            answer_mapping = {
                "A": 0, "B": 1, "C": 2, "D": 3
            }

            correct_answer_text = (
                options[answer_mapping[correct_answer_key]]
                if correct_answer_key in answer_mapping else None
            )

            user_answer = user_answers.get(question_id, '').strip()

            if correct_answer_text and user_answer.lower() == correct_answer_text.lower():
                score += int(quiz["points"])

        passing_score = total_questions * 0.5
        status = "Passed" if score >= passing_score else "Failed"

        attempt_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Insert quiz attempt
        conn.execute("""
            INSERT INTO quiz_attempt
            (course_id, user_id, attempt_date, score, status)
            VALUES (?, ?, ?, ?, ?)
        """, (course_id, user_id, attempt_date, score, status))

        conn.commit()

        # Update progress after quiz attempt
        update_user_progress(user_id, course_id, conn)

        conn.close()

        return render_template(
            "quiz.html",
            course=course,
            quizzes=quizzes,
            score=score,
            status=status
        )

    conn.close()

    return render_template(
        "quiz.html",
        course=course,
        quizzes=quizzes,
        score=score,
        status=status
    )



###### QUIZ ADMIN MANAGEMENT ########
# Route to render add_quiz.html
@app.route('/add_quiz/<int:course_id>')
def add_quiz(course_id):
    return render_template('add_quiz.html', course_id=course_id)

@app.route('/get_quiz/<int:course_id>')
def get_quiz(course_id):
    conn = sqlite3.connect('upskill_vision.db')
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM quiz WHERE course_id = ?", (course_id,)
    )

    quizzes = [{'id': row[0]} for row in cursor.fetchall()]

    conn.close()
    return jsonify(quizzes)

@app.route('/get_single_quiz/<int:quiz_id>')
def get_single_quiz(quiz_id):
    conn = sqlite3.connect('upskill_vision.db')
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM quiz WHERE id = ?", (quiz_id,)
    )

    row = cursor.fetchone()
    conn.close()

    if row:
        return jsonify({
            'id': row[0],
            'question_text': row[2],
            'options': row[3],
            'correct_answer': row[4],
            'points': row[5]
        })

    else:
        return jsonify({"message": "Quiz not found"}), 404

    @app.route('/add_quiz', methods=['POST'])
def add_quiz_question():
    data = request.json

    conn = sqlite3.connect('upskill_vision.db')
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO quiz "
        "(course_id, question_text, options, correct_answer, points) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            data['course_id'],
            data['question_text'],
            data['options'],
            data['correct_answer'],
            data['points']
        )
    )

    conn.commit()
    conn.close()

    return jsonify({"message": "Quiz added successfully"})

@app.route('/update_quiz', methods=['POST'])
def update_quiz():
    data = request.json

    conn = sqlite3.connect('upskill_vision.db')
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE quiz SET question_text = ?, options = ?, "
        "correct_answer = ?, points = ? WHERE id = ?",
        (
            data['question_text'],
            data['options'],
            data['correct_answer'],
            data['points'],
            data['quiz_id']
        )
    )

    conn.commit()
    conn.close()

    return jsonify({"message": "Quiz updated successfully"})

@app.route('/delete_quiz/<int:quiz_id>', methods=['POST'])
def delete_quiz(quiz_id):
    conn = sqlite3.connect('upskill_vision.db')
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM quiz WHERE id = ?", (quiz_id,)
    )

    conn.commit()
    conn.close()

    return jsonify({"message": "Quiz deleted successfully"})
