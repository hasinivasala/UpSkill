"""Course setup and administration routes for the shared Flask app."""

from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

from flask import flash, jsonify, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename


def register_course_management(app, connect, notify_new_course):
    """Register the existing course URLs and endpoint names on the Flask app."""

    def get_instructors():
        with closing(connect()) as connection:
            return connection.execute("SELECT id, name FROM users WHERE LOWER(role) = 'instructor'").fetchall()

    def course_fields():
        form = request.form
        start = datetime.strptime(form['start_date'], '%Y-%m-%d')
        weeks = int(form['duration'])
        end = (start + timedelta(weeks=weeks)).strftime('%Y-%m-%d')
        return (form['course_title'], form['description'], weeks, form['instructor_id'],
                form['start_date'], end, form['video_path'])

    def save_image():
        upload = request.files.get('course_image')
        if upload and upload.filename:
            filename = secure_filename(upload.filename)
            if not filename:
                raise ValueError('Choose an image file with a valid filename.')
            path = Path(app.config['UPLOAD_FOLDER']) / filename
            upload.save(path)
            return path.as_posix()
        return None

    @app.route('/add_course', methods=['GET'])
    def add_course_form():
        return render_template('add_course.html', instructors=get_instructors())

    @app.route('/add_course', methods=['POST'])
    def add_course():
        try:
            title, description, weeks, instructor, start, end, video = course_fields()
            image = save_image()
            with closing(connect()) as connection, connection:
                connection.execute('''
                    INSERT INTO courses (title, description, duration, instructor_id,
                                         start_date, end_date, image_path, video_path)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (title, description, weeks, instructor, start, end, image, video))
            notify_new_course(title, description, start, end)
            flash('Course added successfully! Notifications sent.', 'success')
            return redirect(url_for('admin_dashboard'))
        except Exception as error:
            flash(f'Error adding course: {error}', 'danger')
            return redirect(url_for('add_course_form'))

    @app.route('/courses')
    def courses():
        search_query = request.args.get('search', '').strip()
        with closing(connect()) as connection:
            items = connection.execute('''
                SELECT c.id, c.title, c.description, c.duration, u.name, c.image_path
                FROM courses c LEFT JOIN users u ON c.instructor_id = u.id
            ''').fetchall()
        if search_query:
            items = [course for course in items if search_query.lower() in course[1].lower()]
        return render_template('courses.html', courses=items, search_query=search_query)

    @app.route('/edit_course/<int:course_id>')
    def edit_course(course_id):
        with closing(connect()) as connection:
            course = connection.execute('''
                SELECT id, title, description, duration, instructor_id, start_date,
                       end_date, image_path, video_path FROM courses WHERE id = ?
            ''', (course_id,)).fetchone()
        if not course:
            flash('Course not found', 'danger')
            return redirect(url_for('courses'))
        return render_template('edit_course.html', course=course, instructors=get_instructors())

    @app.route('/update_course', methods=['POST'])
    def update_course():
        course_id = request.form.get('course_id', type=int)
        if course_id is None:
            flash('Choose a course to update.', 'danger')
            return redirect(url_for('courses'))
        try:
            title, description, weeks, instructor, start, end, video = course_fields()
            image = save_image() or request.form.get('current_image') or None
            with closing(connect()) as connection, connection:
                connection.execute('''
                    UPDATE courses SET title = ?, description = ?, instructor_id = ?,
                        start_date = ?, duration = ?, end_date = ?, image_path = COALESCE(?, image_path),
                        video_path = ? WHERE id = ?
                ''', (title, description, instructor, start, weeks, end, image, video, course_id))
            flash('Course updated successfully!', 'success')
            return redirect(url_for('courses'))
        except Exception as error:
            flash(f'Error updating course: {error}', 'danger')
            return redirect(url_for('edit_course', course_id=course_id))

    @app.route('/delete_course/<int:course_id>', methods=['POST'])
    def delete_course(course_id):
        with closing(connect()) as connection, connection:
            connection.execute('DELETE FROM courses WHERE id = ?', (course_id,))
        return jsonify(success=True)
