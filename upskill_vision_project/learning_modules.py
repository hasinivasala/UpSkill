"""Module authoring and the learner course page for the shared Flask app."""

import re
from contextlib import closing

from flask import jsonify, redirect, render_template, request, session, url_for


def register_learning_modules(app, connect):
    """Register the existing module editor and learner course endpoints."""

    @app.route('/add_module/<int:course_id>')
    def add_module_page(course_id):
        return render_template('add_module.html', course_id=course_id)

    @app.route('/get_modules/<int:course_id>')
    def get_modules(course_id):
        with closing(connect()) as connection:
            modules = connection.execute('SELECT * FROM module WHERE course_id = ?', (course_id,)).fetchall()
        return jsonify([dict(module) for module in modules])

    @app.route('/get_module/<int:module_id>')
    def get_module(module_id):
        with closing(connect()) as connection:
            module = connection.execute('SELECT * FROM module WHERE id = ?', (module_id,)).fetchone()
        if module is None:
            return jsonify(error='Module not found'), 404
        return jsonify(dict(module))

    @app.route('/add_module', methods=['POST'])
    def add_module():
        data = request.json
        with closing(connect()) as connection, connection:
            connection.execute('INSERT INTO module (course_id, title, content, learning_points) VALUES (?, ?, ?, ?)',
                               (data['course_id'], data['title'], data['content'], data['learning_points']))
        return jsonify(message='Module added successfully!')

    @app.route('/update_module', methods=['POST'])
    def update_module():
        data = request.json
        with closing(connect()) as connection, connection:
            connection.execute('UPDATE module SET title = ?, content = ?, learning_points = ? WHERE id = ?',
                               (data['title'], data['content'], data['learning_points'], data['module_id']))
        return jsonify(message='Module updated successfully!')

    @app.route('/delete_module/<int:module_id>', methods=['POST'])
    def delete_module(module_id):
        with closing(connect()) as connection, connection:
            connection.execute('DELETE FROM module WHERE id = ?', (module_id,))
        return jsonify(message='Module deleted successfully!')

    @app.route('/view_course/<int:course_id>')
    def view_course(course_id):
        if 'user_email' not in session or session.get('role') != 'user':
            return redirect(url_for('login'))

        with closing(connect()) as connection:
            course = connection.execute('SELECT * FROM courses WHERE id = ?', (course_id,)).fetchone()
            if course is None:
                return 'Course not found', 404
            user = connection.execute('SELECT id FROM users WHERE email = ?', (session['user_email'],)).fetchone()
            if user is None:
                return 'User not found', 404
            modules = connection.execute('SELECT * FROM module WHERE course_id = ?', (course_id,)).fetchall()
            quizzes = connection.execute('SELECT * FROM quiz WHERE course_id = ?', (course_id,)).fetchall()
            enrollment = connection.execute('SELECT status, progress FROM enrollment WHERE course_id = ? AND user_id = ?',
                                            (course_id, user['id'])).fetchone()

        status = enrollment['status'] if enrollment else 'Not Enrolled'
        progress = enrollment['progress'] if enrollment else 0
        learning_outcomes = ', '.join(module['title'] for module in modules) if modules else 'No modules available.'
        video = re.search(r'(?:v=|youtu\.be/|embed/|v/|shorts/)([a-zA-Z0-9_-]{11})', course['video_path'] or '')
        return render_template('user_modules.html', course=course, modules=modules, quizzes=quizzes,
                               status=status, progress=progress, course_completed=status == 'Completed',
                               learning_outcomes=learning_outcomes, youtube_id=video.group(1) if video else None)
