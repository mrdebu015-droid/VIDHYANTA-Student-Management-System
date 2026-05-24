from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file, jsonify, abort
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from bson.objectid import ObjectId
from extensions import mongo, mail, socketio, cors, cache, jwt, limiter
from auth_utils import AdvancedAuth
from utils.file_uploads import save_upload, ensure_upload_dirs
from utils.notify import push_notification
from utils.dotenv_path import get_dotenv_abspath
from dotenv import load_dotenv
import io
import logging
import os
import mimetypes

_APP_ROOT = os.path.dirname(os.path.abspath(__file__))
_ENV_PATH = get_dotenv_abspath()
_dotenv_loaded = load_dotenv(_ENV_PATH, override=True, encoding='utf-8')

logging.basicConfig(level=logging.INFO)
_log = logging.getLogger('student_management')
_gemini_probe = (os.getenv('GEMINI_API_KEY') or '').strip()
_log.info(
    'dotenv path=%s file_exists=%s loaded=%s GEMINI_API_KEY_len=%s',
    _ENV_PATH,
    os.path.isfile(_ENV_PATH),
    _dotenv_loaded,
    len(_gemini_probe),
)
print(
    f"[app] dotenv={_ENV_PATH} exists={os.path.isfile(_ENV_PATH)} "
    f"loaded={_dotenv_loaded} GEMINI_API_KEY_len={len(_gemini_probe)}",
    flush=True,
)

# Create Flask app
app = Flask(__name__)

# Basic configuration
app.secret_key = os.environ.get('SECRET_KEY', 'supersecretkey-advanced-2024')
app.config["MONGO_URI"] = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/student_management_advanced')
app.config["MAX_CONTENT_LENGTH"] = int(os.environ.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))
STATIC_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static')
ensure_upload_dirs(STATIC_ROOT)

# Initialize core extensions
mongo.init_app(app)

# Initialize optional extensions if available
if mail:
    try:
        mail.init_app(app)
    except:
        mail = None

if socketio:
    try:
        socketio.init_app(app, cors_allowed_origins="*")
    except:
        socketio = None

if cors:
    try:
        cors.init_app(app)
    except:
        cors = None

if cache:
    try:
        cache.init_app(app)
    except:
        cache = None

if jwt:
    try:
        jwt.init_app(app)
    except:
        jwt = None

if limiter:
    try:
        limiter.init_app(app)
    except:
        limiter = None

# Normalize dates from stored documents
def normalize_date(value):
    if isinstance(value, str):
        try:
            return datetime.strptime(value, '%Y-%m-%d')
        except ValueError:
            try:
                return datetime.fromisoformat(value)
            except ValueError:
                return value
    return value

# Initialize AI features if available
try:
    from ai_features import AIAnalytics, SmartNotifications
    ai_analytics = AIAnalytics(mongo.db)
    smart_notifications = SmartNotifications(mongo.db, socketio)
except ImportError:
    ai_analytics = None
    smart_notifications = None

# Import and register API routes if available
try:
    from api_routes import api_bp
    app.register_blueprint(api_bp)
except ImportError:
    pass

# Import SocketIO events if available
try:
    import socketio_events
except ImportError:
    pass

# Collections
users_collection = mongo.db.users
courses_collection = mongo.db.courses
assignments_collection = mongo.db.assignments
grades_collection = mongo.db.grades
attendance_collection = mongo.db.attendance
notifications_collection = mongo.db.notifications
submissions_collection = mongo.db.submissions  # collection for student submissions


def submission_file_response(submission, download=False):
    """Stream submission file from disk or legacy GridFS-style bytes."""
    name = submission.get('original_filename') or submission.get('filename') or 'submission'
    mimetype = submission.get('mimetype') or mimetypes.guess_type(name)[0] or 'application/octet-stream'
    rel = submission.get('file_path') or submission.get('relative_static_path')
    if rel:
        path = os.path.join(STATIC_ROOT, rel.replace('/', os.sep))
        if os.path.isfile(path):
            return send_file(
                path,
                as_attachment=download,
                download_name=name if download else None,
                mimetype=mimetype if not download else None,
                max_age=0,
            )
    if submission.get('file'):
        data = submission['file']
        buf = io.BytesIO(data if isinstance(data, (bytes, bytearray)) else bytes(data))
        buf.seek(0)
        return send_file(
            buf,
            as_attachment=download,
            download_name=name if download else None,
            mimetype=mimetype if not download else None,
        )
    return None


def can_view_submission(submission):
    if 'user' not in session:
        return False
    u, role = session['user'], session.get('role')
    if role == 'teacher' and submission.get('teacher') == u:
        return True
    if role == 'student' and submission.get('student') == u:
        return True
    return False


def assignment_title_for_id(aid):
    doc = assignments_collection.find_one({'_id': aid})
    return doc['title'] if doc else 'Unknown Assignment'


# ---------------------- HOME ----------------------
@app.route('/')
def index():
    if 'user' in session:
        if session['role'] == 'student':
            return redirect(url_for('student_dashboard'))
        elif session['role'] == 'teacher':
            return redirect(url_for('teacher_dashboard'))
    return redirect(url_for('login'))

# ---------------------- REGISTER ----------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']

        if users_collection.find_one({'username': username}):
            flash("Username already exists. Please choose another.", "danger")
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)
        users_collection.insert_one({
            'username': username,
            'password': hashed_password,
            'role': role
        })

        flash("Registration successful! You can login now.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')

# ---------------------- LOGIN ----------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        try:
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '').strip()
            role = request.form.get('role', '').strip()

            if not username or not password or not role:
                flash("Please fill in all fields!", "danger")
                return render_template('login.html')

            user = users_collection.find_one({'username': username, 'role': role})
            if user and check_password_hash(user['password'], password):
                session['user'] = username
                session['role'] = role
                flash("Login successful!", "success")

                if role == "student":
                    return redirect(url_for('student_dashboard'))
                elif role == "teacher":
                    return redirect(url_for('teacher_dashboard'))
            else:
                flash("Invalid username, password, or role!", "danger")
        except Exception as e:
            print(f"Login error: {e}")
            flash("An error occurred during login. Please try again.", "danger")

    return render_template('login.html')

# ---------------------- LOGOUT ----------------------
@app.route('/logout', methods=['GET', 'POST'])
def logout():
    session.pop('user', None)
    session.pop('role', None)
    session.pop('username', None)
    session.modified = True
    flash("You have been logged out.", "info")
    return redirect(url_for('login'))

# ---------------------- STUDENT DASHBOARD ----------------------
@app.route('/student/dashboard')
def student_dashboard():
    if 'user' not in session or session['role'] != 'student':
        flash("Please login as student first.", "warning")
        return redirect(url_for('login'))

    username = session['user']

    # Stats
    stats = {
        'total_courses': courses_collection.count_documents({}),
        'total_assignments': assignments_collection.count_documents({}),
        'pending_assignments': submissions_collection.count_documents({'student': username, 'graded': False}),
        'graded_assignments': grades_collection.count_documents({'student': username}),
        'notifications': notifications_collection.count_documents({})
    }

    courses = list(courses_collection.find())
    assignments = list(assignments_collection.find())
    for assignment in assignments:
        assignment['due_date'] = normalize_date(assignment.get('due_date'))
        sub = submissions_collection.find_one({
            'assignment_id': assignment['_id'],
            'student': username
        })
        assignment['submitted'] = sub is not None
        assignment['graded'] = bool(sub and sub.get('graded'))
    grades = list(grades_collection.find({'student': username}))
    attendance = list(attendance_collection.find({'student': username}))
    notifications = list(notifications_collection.find({
        '$or': [
            {'recipient': 'all_students'},
            {'recipient': username},
            {'recipient': {'$exists': False}},
        ]
    }).sort("timestamp", -1).limit(25))
    submissions = list(submissions_collection.find({'student': username}))

    return render_template(
        'dashboard_student.html',
        username=username,
        stats=stats,
        courses=courses,
        assignments=assignments,
        grades=grades,
        attendance=attendance,
        notifications=notifications,
        submissions=submissions
    )

# ---------------------- TEACHER DASHBOARD ----------------------
@app.route('/teacher/dashboard')
def teacher_dashboard():
    if 'user' not in session or session['role'] != 'teacher':
        flash("Please login as teacher first.", "warning")
        return redirect(url_for('login'))

    username = session['user']

    courses = list(courses_collection.find({'teacher': username}))
    assignments = list(assignments_collection.find({'teacher': username}))
    for assignment in assignments:
        assignment['due_date'] = normalize_date(assignment.get('due_date'))

    notifications = list(notifications_collection.find({
        '$or': [{'sender': username}, {'recipient': username}]
    }).sort("timestamp", -1).limit(40))

    sub_student = request.args.get('sub_student', '').strip()
    sub_assignment = request.args.get('sub_assignment', '').strip()
    sub_q = {'teacher': username}
    if sub_student:
        sub_q['student'] = {'$regex': sub_student, '$options': 'i'}
    if sub_assignment:
        aid_list = [a['_id'] for a in assignments_collection.find({
            'teacher': username,
            'title': {'$regex': sub_assignment, '$options': 'i'}
        })]
        sub_q['assignment_id'] = {'$in': aid_list} if aid_list else {'$in': []}

    submissions = list(submissions_collection.find(sub_q).sort('submitted_on', -1).limit(100))
    for sub in submissions:
        sub['assignment_title'] = assignment_title_for_id(sub.get('assignment_id'))
    
    # Get all students (users with role 'student')
    students = list(users_collection.find({'role': 'student'}))
    
    # Get attendance records for this teacher's courses
    attendance = list(attendance_collection.find({'course': {'$in': [course['name'] for course in courses]}}))

    stats = {
        'total_courses': len(courses),
        'total_assignments': len(assignments),
        'pending_submissions': submissions_collection.count_documents({
            'teacher': username,
            'graded': False
        }),
        'notifications': len(notifications)
    }

    return render_template(
        'dashboard_teacher.html',
        username=username,
        stats=stats,
        courses=courses,
        assignments=assignments,
        notifications=notifications,
        submissions=submissions,
        students=students,
        attendance=attendance,
        filter_sub_student=sub_student,
        filter_sub_assignment=sub_assignment,
    )

# ---------------------- COURSES ----------------------
@app.route('/courses', methods=['GET', 'POST'])
def courses():
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST':
        course_name = request.form['course_name']
        teacher = session['user']
        courses_collection.insert_one({'name': course_name, 'teacher': teacher})
        flash("Course added successfully!", "success")
        return redirect(url_for('courses'))

    if session['role'] == 'teacher':
        courses = list(courses_collection.find({'teacher': session['user']}))
    else:
        courses = list(courses_collection.find())

    return render_template('courses.html', courses=courses)
    # ---------------------- MARK ATTENDANCE ----------------------
@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    if 'user' not in session or session['role'] != 'teacher':
        flash("Please login as teacher first.", "warning")
        return redirect(url_for('login'))

    student = request.form['student']
    course = request.form['course']
    status = request.form['status']
    date = datetime.now()

    attendance_collection.insert_one({
        'student': student,
        'course': course,
        'status': status,
        'date': date
    })
    flash("Attendance marked successfully!", "success")
    return redirect(url_for('teacher_dashboard'))


# ---------------------- ASSIGNMENTS ----------------------
@app.route('/assignments', methods=['GET', 'POST'])
def assignments():
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST' and session['role'] == 'teacher':
        title = request.form['title']
        course = request.form['course']
        due_date_str = request.form['due_date']
        teacher = session['user']
        due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
        doc = {
            'title': title,
            'course': course,
            'due_date': due_date,
            'teacher': teacher,
            'status': request.form.get('status') or 'pending',
        }
        up = request.files.get('attachment')
        if up and up.filename:
            info = save_upload(up, STATIC_ROOT, 'assignments')
            if info:
                doc['attachment_original_name'] = info['original_filename']
                doc['file_path'] = info['relative_static_path']
                doc['mimetype'] = info['mimetype']
            else:
                flash("Invalid or disallowed attachment type.", "warning")
        res = assignments_collection.insert_one(doc)
        push_notification(
            mongo.db,
            "New assignment",
            f'"{title}" for {course} — due {due_date_str}',
            teacher,
            'all_students',
        )
        flash("Assignment created successfully!", "success")
        return redirect(url_for('assignments'))

    if session['role'] == 'teacher':
        assignments = list(assignments_collection.find({'teacher': session['user']}))
        courses = list(courses_collection.find({'teacher': session['user']}))
    else:
        assignments = list(assignments_collection.find())
        courses = list(courses_collection.find())

    # Normalize assignment due dates
    for assignment in assignments:
        assignment['due_date'] = normalize_date(assignment.get('due_date'))

    if session['role'] != 'teacher':
        student = session['user']
        for assignment in assignments:
            submission = submissions_collection.find_one({
                'assignment_id': assignment['_id'],
                'student': student
            })
            assignment['submitted'] = submission is not None

    return render_template('assignments.html', assignments=assignments, courses=courses)

@app.route('/assignments_student')
def assignments_student():
    if 'user' not in session or session['role'] != 'student':
        flash("Please login as student first.", "warning")
        return redirect(url_for('login'))

    assignments = list(assignments_collection.find())
    courses = list(courses_collection.find())
    student = session['user']
    for assignment in assignments:
        assignment['due_date'] = normalize_date(assignment.get('due_date'))
        submission = submissions_collection.find_one({
            'assignment_id': assignment['_id'],
            'student': student
        })
        assignment['submitted'] = submission is not None
        assignment['submission_id'] = str(submission['_id']) if submission else None
        assignment['graded'] = bool(submission and submission.get('graded'))
        assignment['grade'] = submission.get('grade') if submission else None
        assignment['course_name'] = assignment['course']
        due = assignment['due_date']
        assignment['countdown_label'] = ''
        if due and isinstance(due, datetime):
            delta = due.replace(hour=23, minute=59, second=59) - datetime.now()
            if delta.total_seconds() < 0:
                assignment['countdown_label'] = 'Overdue'
            else:
                days = delta.days
                hrs = int(delta.seconds // 3600)
                if days > 0:
                    assignment['countdown_label'] = f'Due in {days} day{"s" if days != 1 else ""}'
                elif hrs > 0:
                    assignment['countdown_label'] = f'Due in {hrs} hour{"s" if hrs != 1 else ""}'
                else:
                    assignment['countdown_label'] = 'Due soon'

    current_date = datetime.now()
    return render_template('assignments_student.html', assignments=assignments, current_date=current_date)

# ---------------------- SUBMISSIONS ----------------------
@app.route('/submit_assignment', methods=['POST'])
@app.route('/submit_assignment/<assignment_id>', methods=['POST'])
def submit_assignment(assignment_id=None):
    if 'user' not in session or session['role'] != 'student':
        flash("Please login as student first.", "warning")
        return redirect(url_for('login'))

    student = session['user']
    if not assignment_id:
        assignment_id = request.form.get('assignment_id')

    if not assignment_id:
        flash("Missing assignment ID.", "danger")
        return redirect(url_for('assignments_student'))

    file = request.files.get('file')
    if not file or file.filename == '':
        flash("Please choose a file to submit.", "warning")
        return redirect(url_for('assignments_student'))

    assignment = assignments_collection.find_one({'_id': ObjectId(assignment_id)})
    if not assignment:
        flash("Assignment not found.", "danger")
        return redirect(url_for('assignments_student'))

    info = save_upload(file, STATIC_ROOT, 'submissions')
    if not info:
        flash("Invalid file type or empty file.", "danger")
        return redirect(url_for('assignments_student'))

    existing = submissions_collection.find_one({
        'assignment_id': ObjectId(assignment_id),
        'student': student,
    })
    doc = {
        'assignment_id': ObjectId(assignment_id),
        'student': student,
        'teacher': assignment['teacher'],
        'original_filename': info['original_filename'],
        'filename': info['original_filename'],
        'stored_filename': info['stored_filename'],
        'file_path': info['relative_static_path'],
        'mimetype': info['mimetype'],
        'graded': False,
        'submitted_on': datetime.now(),
    }
    if existing:
        submissions_collection.replace_one({'_id': existing['_id']}, doc)
        flash("Submission updated successfully!", "success")
    else:
        submissions_collection.insert_one(doc)
        flash("Assignment submitted successfully!", "success")

    push_notification(
        mongo.db,
        "New submission",
        f'{student} submitted "{assignment.get("title", "assignment")}"',
        student,
        assignment['teacher'],
    )
    return redirect(url_for('assignments_student'))


@app.route('/submissions/<submission_id>/file')
def view_submission_file(submission_id):
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))
    try:
        sub = submissions_collection.find_one({'_id': ObjectId(submission_id)})
    except Exception:
        sub = None
    if not sub or not can_view_submission(sub):
        abort(404)
    download = request.args.get('download') == '1'
    resp = submission_file_response(sub, download=download)
    if resp is None:
        flash("File not available for this submission.", "warning")
        return redirect(url_for('teacher_dashboard') if session.get('role') == 'teacher' else url_for('assignments_student'))
    return resp


@app.route('/assignments/<assignment_id>/attachment')
def download_assignment_attachment(assignment_id):
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))
    try:
        assn = assignments_collection.find_one({'_id': ObjectId(assignment_id)})
    except Exception:
        assn = None
    if not assn or not assn.get('file_path'):
        flash("No attachment for this assignment.", "info")
        return redirect(url_for('assignments_student') if session.get('role') == 'student' else url_for('assignments'))
    u, role = session['user'], session.get('role')
    if role == 'teacher' and assn.get('teacher') != u:
        abort(403)
    if role == 'student':
        pass
    path = os.path.join(STATIC_ROOT, assn['file_path'].replace('/', os.sep))
    if not os.path.isfile(path):
        flash("Attachment missing on server.", "danger")
        return redirect(url_for('assignments_student') if role == 'student' else url_for('assignments'))
    name = assn.get('attachment_original_name') or os.path.basename(path)
    return send_file(
        path,
        as_attachment=request.args.get('download', '1') != '0',
        download_name=name,
    )


@app.route('/chatbot', methods=['POST'])
def chatbot():
    load_dotenv(_ENV_PATH, override=True, encoding='utf-8')
    if 'user' not in session:
        return jsonify({'ok': False, 'error': 'Please sign in to use the assistant.', 'reply': None}), 401
    data = request.get_json(silent=True) or {}
    message = (data.get('message') or '').strip()
    if not message:
        return jsonify({'ok': False, 'error': 'Please enter a message.', 'reply': None}), 400
    try:
        from utils.gemini_chat import generate_reply, get_gemini_api_key, dotenv_file

        k = get_gemini_api_key()
        app.logger.info(
            'chatbot POST dotenv=%s key_present=%s key_len=%s',
            dotenv_file(),
            bool(k),
            len(k) if k else 0,
        )
        history = data.get('history') if isinstance(data.get('history'), list) else []
        reply = generate_reply(message, history=history)
        return jsonify({'ok': True, 'reply': reply, 'error': None})
    except ValueError as e:
        app.logger.warning('chatbot config: %s', e)
        return jsonify({'ok': False, 'reply': None, 'error': str(e)}), 503
    except RuntimeError as e:
        app.logger.warning('chatbot gemini: %s', e)
        return jsonify({
            'ok': False,
            'reply': None,
            'error': 'Gemini request failed. Check server log, GEMINI_MODEL, and API key access.',
        }), 502
    except Exception:
        app.logger.exception('chatbot failure')
        return jsonify({
            'ok': False,
            'reply': None,
            'error': 'Unexpected server error. Check logs.',
        }), 500


# ---------------------- NOTIFICATIONS ----------------------
@app.route('/notifications', methods=['GET', 'POST'])
def notifications():
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST' and session['role'] == 'teacher':
        message = request.form['message']
        sender = session['user']
        notifications_collection.insert_one({
            'message': message,
            'sender': sender,
            'timestamp': datetime.now()
        })
        flash("Notification sent successfully!", "success")
        return redirect(url_for('notifications'))

    notifications = list(notifications_collection.find().sort("timestamp", -1))
    return render_template('notifications.html', notifications=notifications)
    # ---------------------- ADD STUDENT ----------------------
@app.route('/add_student', methods=['POST'])
def add_student():
    if 'user' not in session or session['role'] != 'teacher':
        flash("Please login as teacher first.", "warning")
        return redirect(url_for('login'))

    name = request.form['student_name']
    username = request.form['student_username']

    if users_collection.find_one({'username': username}):
        flash("Student username already exists!", "danger")
        return redirect(url_for('teacher_dashboard'))

    # Add student as a user with role 'student'
    users_collection.insert_one({
        'username': username,
        'name': name,
        'role': 'student',
        'password': generate_password_hash('123456')  # default password
    })

    flash(f"Student {name} added successfully!", "success")
    return redirect(url_for('teacher_dashboard'))

# ---------------------- EDIT ATTENDANCE ----------------------
@app.route('/edit_attendance/<attendance_id>', methods=['GET', 'POST'])
def edit_attendance(attendance_id):
    if 'user' not in session or session['role'] != 'teacher':
        flash("Please login as teacher first.", "warning")
        return redirect(url_for('login'))

    att = attendance_collection.find_one({'_id': ObjectId(attendance_id)})

    if request.method == 'POST':
        status = request.form['status']
        attendance_collection.update_one(
            {'_id': ObjectId(attendance_id)},
            {'$set': {'status': status}}
        )
        flash("Attendance updated successfully!", "success")
        return redirect(url_for('teacher_dashboard'))

    return render_template('edit_attendance.html', att=att)

# ---------------------- DELETE ATTENDANCE ----------------------
@app.route('/delete_attendance/<attendance_id>')
def delete_attendance(attendance_id):
    if 'user' not in session or session['role'] != 'teacher':
        flash("Please login as teacher first.", "warning")
        return redirect(url_for('login'))

    attendance_collection.delete_one({'_id': ObjectId(attendance_id)})
    flash("Attendance record deleted successfully!", "success")
    return redirect(url_for('teacher_dashboard'))

# ---------------------- GRADE MANAGEMENT ----------------------
@app.route('/grades', methods=['GET', 'POST'])
def grades():
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST' and session['role'] == 'teacher':
        student = request.form['student']
        assignment_id = request.form['assignment_id']
        grade = float(request.form['grade'])
        feedback = request.form.get('feedback', '')
        
        # Update or create grade record
        grades_collection.update_one(
            {'student': student, 'assignment_id': ObjectId(assignment_id)},
            {
                '$set': {
                    'student': student,
                    'assignment_id': ObjectId(assignment_id),
                    'grade': grade,
                    'feedback': feedback,
                    'graded_by': session['user'],
                    'graded_on': datetime.now()
                }
            },
            upsert=True
        )
        
        # Mark submission as graded
        submissions_collection.update_one(
            {'student': student, 'assignment_id': ObjectId(assignment_id)},
            {'$set': {'graded': True, 'grade': grade, 'graded_on': datetime.now()}}
        )
        atitle = assignment_title_for_id(ObjectId(assignment_id))
        push_notification(
            mongo.db,
            "Grade posted",
            f'Your submission for "{atitle}" was graded: {grade}%',
            session['user'],
            student,
        )
        flash("Grade submitted successfully!", "success")
        return redirect(url_for('grades'))

    if session['role'] == 'teacher':
        pending_submissions = list(submissions_collection.find({'teacher': session['user'], 'graded': False}))
        graded_submissions = list(submissions_collection.find({'teacher': session['user'], 'graded': True}))
        students = list(users_collection.find({'role': 'student'}))
        assignments = list(assignments_collection.find({'teacher': session['user']}))
        for s in pending_submissions + graded_submissions:
            s['assignment_title'] = assignment_title_for_id(s.get('assignment_id'))
            s['has_file'] = bool(s.get('file_path') or s.get('file'))

        return render_template('grades_teacher.html',
                             pending_submissions=pending_submissions,
                             graded_submissions=graded_submissions,
                             students=students,
                             assignments=assignments)
    else:
        # Student view - show their grades
        student_grades = list(grades_collection.find({'student': session['user']}))
        return render_template('grades_student.html', grades=student_grades)

@app.route('/gradebook')
def gradebook():
    if 'user' not in session or session['role'] != 'teacher':
        flash("Please login as teacher first.", "warning")
        return redirect(url_for('login'))

    # Get all students and assignments for gradebook view
    students = list(users_collection.find({'role': 'student'}))
    assignments = list(assignments_collection.find({'teacher': session['user']}))
    
    # Create gradebook matrix
    gradebook_data = []
    for student in students:
        student_data = {
            'student': student,
            'grades': {},
            'average': 0
        }
        total_grade = 0
        graded_count = 0
        
        for assignment in assignments:
            grade = grades_collection.find_one({
                'student': student['username'],
                'assignment_id': assignment['_id']
            })
            if grade:
                student_data['grades'][assignment['_id']] = grade['grade']
                total_grade += grade['grade']
                graded_count += 1
            else:
                student_data['grades'][assignment['_id']] = None
        
        if graded_count > 0:
            student_data['average'] = round(total_grade / graded_count, 2)
        
        gradebook_data.append(student_data)
    
    return render_template('gradebook.html', 
                         gradebook_data=gradebook_data,
                         assignments=assignments)

# ---------------------- FILE MANAGEMENT ----------------------
@app.route('/upload_resource', methods=['POST'])
def upload_resource():
    if 'user' not in session or session['role'] != 'teacher':
        flash("Please login as teacher first.", "warning")
        return redirect(url_for('login'))

    if 'file' not in request.files:
        flash("No file selected.", "danger")
        return redirect(url_for('resources'))

    file = request.files['file']
    if file.filename == '':
        flash("No file selected.", "danger")
        return redirect(url_for('resources'))

    if file:
        filename = file.filename
        data = file.read()
        content_type = file.content_type
        
        # Store file in MongoDB
        file_doc = {
            'filename': filename,
            'data': data,
            'content_type': content_type,
            'uploaded_by': session['user'],
            'uploaded_on': datetime.now(),
            'course': request.form.get('course', ''),
            'description': request.form.get('description', '')
        }
        
        resources_collection = mongo.db.resources
        resources_collection.insert_one(file_doc)
        flash("Resource uploaded successfully!", "success")

    return redirect(url_for('resources'))

@app.route('/download_resource/<resource_id>')
def download_resource(resource_id):
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    resource = mongo.db.resources.find_one({'_id': ObjectId(resource_id)})
    if not resource:
        flash("Resource not found.", "danger")
        return redirect(url_for('resources'))

    return send_file(
        io.BytesIO(resource['data']),
        as_attachment=True,
        download_name=resource['filename'],
        mimetype=resource['content_type']
    )

@app.route('/resources')
def resources():
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if session['role'] == 'teacher':
        resources = list(mongo.db.resources.find({'uploaded_by': session['user']}))
        courses = list(courses_collection.find({'teacher': session['user']}))
    else:
        resources = list(mongo.db.resources.find())
        courses = list(courses_collection.find())

    return render_template('resources.html', resources=resources, courses=courses)

# ---------------------- ANALYTICS DASHBOARD ----------------------
@app.route('/analytics')
def analytics():
    if 'user' not in session or session['role'] != 'teacher':
        flash("Please login as teacher first.", "warning")
        return redirect(url_for('login'))

    teacher = session['user']
    
    # Course statistics
    courses = list(courses_collection.find({'teacher': teacher}))
    course_stats = []
    
    for course in courses:
        course_name = course['name']
        assignments_count = assignments_collection.count_documents({'course': course_name, 'teacher': teacher})
        students_count = len(set([att['student'] for att in attendance_collection.find({'course': course_name})]))
        
        # Calculate average attendance
        attendance_records = list(attendance_collection.find({'course': course_name}))
        if attendance_records:
            present_count = len([att for att in attendance_records if att['status'] == 'Present'])
            attendance_rate = round((present_count / len(attendance_records)) * 100, 2)
        else:
            attendance_rate = 0
        
        course_stats.append({
            'name': course_name,
            'assignments': assignments_count,
            'students': students_count,
            'attendance_rate': attendance_rate
        })
    
    # Grade statistics
    all_grades = list(grades_collection.find({'graded_by': teacher}))
    if all_grades:
        grade_values = [grade['grade'] for grade in all_grades]
        avg_grade = round(sum(grade_values) / len(grade_values), 2)
        grade_distribution = {
            'A': len([g for g in grade_values if g >= 90]),
            'B': len([g for g in grade_values if 80 <= g < 90]),
            'C': len([g for g in grade_values if 70 <= g < 80]),
            'D': len([g for g in grade_values if 60 <= g < 70]),
            'F': len([g for g in grade_values if g < 60])
        }
    else:
        avg_grade = 0
        grade_distribution = {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'F': 0}
    
    # Recent activity
    recent_activity = []
    recent_submissions = list(submissions_collection.find({'teacher': teacher}).sort('submitted_on', -1).limit(5))
    for submission in recent_submissions:
        recent_activity.append({
            'type': 'submission',
            'student': submission['student'],
            'assignment': assignments_collection.find_one({'_id': submission['assignment_id']}),
            'date': submission['submitted_on']
        })
    
    grade_chart_labels = list(grade_distribution.keys())
    grade_chart_values = list(grade_distribution.values())
    course_chart_labels = [c['name'] for c in course_stats]
    course_chart_assignments = [c['assignments'] for c in course_stats]
    course_chart_students = [c['students'] for c in course_stats]

    return render_template(
        'analytics.html',
        course_stats=course_stats,
        avg_grade=avg_grade,
        grade_distribution=grade_distribution,
        recent_activity=recent_activity,
        grade_chart_labels=grade_chart_labels,
        grade_chart_values=grade_chart_values,
        course_chart_labels=course_chart_labels,
        course_chart_assignments=course_chart_assignments,
        course_chart_students=course_chart_students,
    )

# ---------------------- MESSAGING SYSTEM ----------------------
@app.route('/messages', methods=['GET', 'POST'])
def messages():
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST':
        recipient = request.form['recipient']
        subject = request.form['subject']
        message = request.form['message']
        
        message_doc = {
            'sender': session['user'],
            'recipient': recipient,
            'subject': subject,
            'message': message,
            'sent_on': datetime.now(),
            'read': False
        }
        
        mongo.db.messages.insert_one(message_doc)
        flash("Message sent successfully!", "success")
        return redirect(url_for('messages'))

    # Get messages for current user
    if session['role'] == 'teacher':
        received_messages = list(mongo.db.messages.find({'recipient': session['user']}).sort('sent_on', -1))
        sent_messages = list(mongo.db.messages.find({'sender': session['user']}).sort('sent_on', -1))
        students = list(users_collection.find({'role': 'student'}))
    else:
        received_messages = list(mongo.db.messages.find({'recipient': session['user']}).sort('sent_on', -1))
        sent_messages = list(mongo.db.messages.find({'sender': session['user']}).sort('sent_on', -1))
        teachers = list(users_collection.find({'role': 'teacher'}))
        students = []

    return render_template('messages.html',
                         received_messages=received_messages,
                         sent_messages=sent_messages,
                         students=students if session['role'] == 'teacher' else [],
                         teachers=teachers if session['role'] == 'student' else [])

@app.route('/mark_message_read/<message_id>')
def mark_message_read(message_id):
    if 'user' not in session:
        return redirect(url_for('login'))

    mongo.db.messages.update_one(
        {'_id': ObjectId(message_id), 'recipient': session['user']},
        {'$set': {'read': True}}
    )
    return redirect(url_for('messages'))

# ---------------------- SEARCH FUNCTIONALITY ----------------------
@app.route('/search')
def search():
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    query = request.args.get('q', '')
    type_filter = request.args.get('type', 'all')
    results = {
        'students': [],
        'assignments': [],
        'courses': [],
        'messages': []
    }

    if query:
        if session['role'] == 'teacher' and type_filter in ('all', 'students'):
            results['students'] = list(users_collection.find({
                'role': 'student',
                '$or': [
                    {'username': {'$regex': query, '$options': 'i'}},
                    {'name': {'$regex': query, '$options': 'i'}}
                ]
            }))

        if type_filter in ('all', 'assignments'):
            if session['role'] == 'teacher':
                results['assignments'] = list(assignments_collection.find({
                    'teacher': session['user'],
                    '$or': [
                        {'title': {'$regex': query, '$options': 'i'}},
                        {'course': {'$regex': query, '$options': 'i'}}
                    ]
                }))
            else:
                results['assignments'] = list(assignments_collection.find({
                    '$or': [
                        {'title': {'$regex': query, '$options': 'i'}},
                        {'course': {'$regex': query, '$options': 'i'}}
                    ]
                }))
            for a in results['assignments']:
                a['due_date'] = normalize_date(a.get('due_date'))

        if type_filter in ('all', 'courses'):
            if session['role'] == 'teacher':
                results['courses'] = list(courses_collection.find({
                    'teacher': session['user'],
                    'name': {'$regex': query, '$options': 'i'}
                }))
            else:
                results['courses'] = list(courses_collection.find({
                    'name': {'$regex': query, '$options': 'i'}
                }))

        if type_filter in ('all', 'messages'):
            results['messages'] = list(mongo.db.messages.find({
                '$and': [
                    {'$or': [
                        {'sender': session['user']},
                        {'recipient': session['user']}
                    ]},
                    {'$or': [
                        {'subject': {'$regex': query, '$options': 'i'}},
                        {'message': {'$regex': query, '$options': 'i'}}
                    ]}
                ]
            }))

    return render_template('search.html', query=query, results=results, type_filter=type_filter)

# ---------------------- DATA EXPORT ----------------------
@app.route('/export_data')
def export_data():
    if 'user' not in session or session['role'] != 'teacher':
        flash("Please login as teacher first.", "warning")
        return redirect(url_for('login'))

    import json
    from datetime import datetime

    teacher = session['user']
    
    # Collect all data
    export_data = {
        'export_date': datetime.now().isoformat(),
        'teacher': teacher,
        'courses': list(courses_collection.find({'teacher': teacher})),
        'assignments': list(assignments_collection.find({'teacher': teacher})),
        'grades': list(grades_collection.find({'graded_by': teacher})),
        'attendance': list(attendance_collection.find({'course': {'$in': [course['name'] for course in courses_collection.find({'teacher': teacher})]}})),
        'students': list(users_collection.find({'role': 'student'}))
    }

    # Convert ObjectId to string for JSON serialization
    def convert_objectid(obj):
        if isinstance(obj, ObjectId):
            return str(obj)
        elif isinstance(obj, dict):
            return {key: convert_objectid(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [convert_objectid(item) for item in obj]
        elif isinstance(obj, datetime):
            return obj.isoformat()
        return obj

    export_data = convert_objectid(export_data)

    # Create JSON response
    response = app.response_class(
        response=json.dumps(export_data, indent=2),
        status=200,
        mimetype='application/json'
    )
    response.headers['Content-Disposition'] = f'attachment; filename=student_management_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
    
    return response

# ---------------------- CALENDAR/SCHEDULE ----------------------
@app.route('/schedule', methods=['GET', 'POST'])
def schedule():
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST' and session['role'] == 'teacher':
        title = request.form['title']
        description = request.form.get('description', '')
        date = request.form['date']
        time = request.form['time']
        course = request.form.get('course', '')
        
        event = {
            'title': title,
            'description': description,
            'date': date,
            'time': time,
            'course': course,
            'created_by': session['user'],
            'created_on': datetime.now()
        }
        
        mongo.db.schedule.insert_one(event)
        flash("Event added to schedule!", "success")
        return redirect(url_for('schedule'))

    # Get events
    if session['role'] == 'teacher':
        events = list(mongo.db.schedule.find({'created_by': session['user']}).sort('date', 1))
        courses = list(courses_collection.find({'teacher': session['user']}))
    else:
        events = list(mongo.db.schedule.find().sort('date', 1))
        courses = []

    return render_template('schedule.html', events=events, courses=courses)

# ---------------------- STUDENT ANALYTICS ----------------------
@app.route('/student/analytics')
def student_analytics():
    if 'user' not in session or session['role'] != 'student':
        flash("Please login as student first.", "warning")
        return redirect(url_for('login'))

    username = session['user']
    
    # Get student's data
    student_grades = list(grades_collection.find({'student': username}))
    student_assignments = list(assignments_collection.find())
    student_attendance = list(attendance_collection.find({'student': username}))
    
    # Calculate analytics
    if student_grades:
        grade_values = [grade['grade'] for grade in student_grades]
        avg_grade = round(sum(grade_values) / len(grade_values), 2)
        grade_trend = calculate_grade_trend(grade_values)
        grade_distribution = {
            'A': len([g for g in grade_values if g >= 90]),
            'B': len([g for g in grade_values if 80 <= g < 90]),
            'C': len([g for g in grade_values if 70 <= g < 80]),
            'D': len([g for g in grade_values if 60 <= g < 70]),
            'F': len([g for g in grade_values if g < 60])
        }
    else:
        avg_grade = 0
        grade_trend = 'stable'
        grade_distribution = {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'F': 0}
    
    # Attendance analytics
    if student_attendance:
        total_attendance = len(student_attendance)
        present_count = len([att for att in student_attendance if att['status'] == 'Present'])
        attendance_rate = round((present_count / total_attendance) * 100, 2)
    else:
        attendance_rate = 0
    
    # Study habits
    study_habits = {
        'assignments_completed': len(student_grades),
        'total_assignments': len(student_assignments),
        'completion_rate': round((len(student_grades) / len(student_assignments) * 100) if student_assignments else 0, 2),
        'avg_grade': avg_grade,
        'attendance_rate': attendance_rate
    }
    
    return render_template('student_analytics.html',
                         avg_grade=avg_grade,
                         grade_trend=grade_trend,
                         grade_distribution=grade_distribution,
                         attendance_rate=attendance_rate,
                         study_habits=study_habits,
                         student_grades=student_grades)

def calculate_grade_trend(grades):
    if len(grades) < 2:
        return 'stable'
    
    recent_avg = sum(grades[-3:]) / len(grades[-3:]) if len(grades) >= 3 else grades[-1]
    older_avg = sum(grades[:-3]) / len(grades[:-3]) if len(grades) > 3 else grades[0]
    
    if recent_avg > older_avg + 5:
        return 'improving'
    elif recent_avg < older_avg - 5:
        return 'declining'
    else:
        return 'stable'

# ---------------------- STUDY PLANNER ----------------------
@app.route('/student/planner', methods=['GET', 'POST'])
def student_planner():
    if 'user' not in session or session['role'] != 'student':
        flash("Please login as student first.", "warning")
        return redirect(url_for('login'))

    username = session['user']
    
    if request.method == 'POST':
        title = request.form['title']
        description = request.form.get('description', '')
        due_date_str = request.form['due_date']
        priority = request.form.get('priority', 'medium')
        course = request.form.get('course', '')
        
        due_date = normalize_date(due_date_str)
        
        task = {
            'title': title,
            'description': description,
            'due_date': due_date,
            'priority': priority,
            'course': course,
            'student': username,
            'completed': False,
            'created_on': datetime.now()
        }
        
        mongo.db.study_tasks.insert_one(task)
        flash("Study task added successfully!", "success")
        return redirect(url_for('student_planner'))

    # Get student's study tasks
    tasks = list(mongo.db.study_tasks.find({'student': username}).sort('due_date', 1))
    for task in tasks:
        task['due_date'] = normalize_date(task.get('due_date'))
    courses = list(courses_collection.find())
    
    return render_template('student_planner.html', tasks=tasks, courses=courses)

@app.route('/student/planner/complete/<task_id>')
def complete_study_task(task_id):
    if 'user' not in session or session['role'] != 'student':
        flash("Please login as student first.", "warning")
        return redirect(url_for('login'))

    mongo.db.study_tasks.update_one(
        {'_id': ObjectId(task_id), 'student': session['user']},
        {'$set': {'completed': True, 'completed_on': datetime.now()}}
    )
    flash("Task marked as completed!", "success")
    return redirect(url_for('student_planner'))

# ---------------------- ACHIEVEMENTS SYSTEM ----------------------
@app.route('/student/achievements')
def student_achievements():
    if 'user' not in session or session['role'] != 'student':
        flash("Please login as student first.", "warning")
        return redirect(url_for('login'))

    username = session['user']
    
    # Get student's data for achievement calculation
    student_grades = list(grades_collection.find({'student': username}))
    student_attendance = list(attendance_collection.find({'student': username}))
    student_tasks = list(mongo.db.study_tasks.find({'student': username}))
    
    # Calculate achievements
    achievements = []
    
    # Grade-based achievements
    if student_grades:
        avg_grade = sum([grade['grade'] for grade in student_grades]) / len(student_grades)
        if avg_grade >= 90:
            achievements.append({'name': 'Straight A Student', 'description': 'Maintain an A average', 'icon': '🏆', 'earned': True})
        elif avg_grade >= 80:
            achievements.append({'name': 'Honor Roll', 'description': 'Maintain a B+ average', 'icon': '🥇', 'earned': True})
        
        if len(student_grades) >= 10:
            achievements.append({'name': 'Assignment Master', 'description': 'Complete 10+ assignments', 'icon': '📝', 'earned': True})
    
    # Attendance achievements
    if student_attendance:
        present_count = len([att for att in student_attendance if att['status'] == 'Present'])
        if present_count >= 20:
            achievements.append({'name': 'Perfect Attendance', 'description': 'Attend 20+ classes', 'icon': '🎯', 'earned': True})
    
    # Study habit achievements
    completed_tasks = len([task for task in student_tasks if task.get('completed', False)])
    if completed_tasks >= 5:
        achievements.append({'name': 'Study Champion', 'description': 'Complete 5+ study tasks', 'icon': '📚', 'earned': True})
    
    # Add some unearned achievements for motivation
    all_achievements = [
        {'name': 'Straight A Student', 'description': 'Maintain an A average', 'icon': '🏆', 'earned': any(a['name'] == 'Straight A Student' for a in achievements)},
        {'name': 'Honor Roll', 'description': 'Maintain a B+ average', 'icon': '🥇', 'earned': any(a['name'] == 'Honor Roll' for a in achievements)},
        {'name': 'Assignment Master', 'description': 'Complete 10+ assignments', 'icon': '📝', 'earned': any(a['name'] == 'Assignment Master' for a in achievements)},
        {'name': 'Perfect Attendance', 'description': 'Attend 20+ classes', 'icon': '🎯', 'earned': any(a['name'] == 'Perfect Attendance' for a in achievements)},
        {'name': 'Study Champion', 'description': 'Complete 5+ study tasks', 'icon': '📚', 'earned': any(a['name'] == 'Study Champion' for a in achievements)},
        {'name': 'Early Bird', 'description': 'Submit assignments before deadline', 'icon': '🐦', 'earned': False},
        {'name': 'Team Player', 'description': 'Participate in group activities', 'icon': '👥', 'earned': False},
        {'name': 'Curious Mind', 'description': 'Ask questions in class', 'icon': '🤔', 'earned': False}
    ]
    
    return render_template('student_achievements.html', achievements=all_achievements)

# ---------------------- PERSONAL NOTES ----------------------
@app.route('/student/notes', methods=['GET', 'POST'])
def student_notes():
    if 'user' not in session or session['role'] != 'student':
        flash("Please login as student first.", "warning")
        return redirect(url_for('login'))

    username = session['user']
    
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        course = request.form.get('course', '')
        tags = request.form.get('tags', '').split(',')
        tags = [tag.strip() for tag in tags if tag.strip()]
        
        note = {
            'title': title,
            'content': content,
            'course': course,
            'tags': tags,
            'student': username,
            'created_on': datetime.now(),
            'updated_on': datetime.now()
        }
        
        mongo.db.student_notes.insert_one(note)
        flash("Note saved successfully!", "success")
        return redirect(url_for('student_notes'))

    # Get student's notes
    notes = list(mongo.db.student_notes.find({'student': username}).sort('updated_on', -1))
    courses = list(courses_collection.find())
    
    return render_template('student_notes.html', notes=notes, courses=courses)

@app.route('/student/notes/edit/<note_id>', methods=['GET', 'POST'])
def edit_student_note(note_id):
    if 'user' not in session or session['role'] != 'student':
        flash("Please login as student first.", "warning")
        return redirect(url_for('login'))

    note = mongo.db.student_notes.find_one({'_id': ObjectId(note_id), 'student': session['user']})
    if not note:
        flash("Note not found.", "danger")
        return redirect(url_for('student_notes'))

    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        course = request.form.get('course', '')
        tags = request.form.get('tags', '').split(',')
        tags = [tag.strip() for tag in tags if tag.strip()]
        
        mongo.db.student_notes.update_one(
            {'_id': ObjectId(note_id)},
            {'$set': {
                'title': title,
                'content': content,
                'course': course,
                'tags': tags,
                'updated_on': datetime.now()
            }}
        )
        flash("Note updated successfully!", "success")
        return redirect(url_for('student_notes'))

    courses = list(courses_collection.find())
    return render_template('edit_student_note.html', note=note, courses=courses)

# ---------------------- ADD SAMPLE DATA ----------------------
@app.route('/add_sample_data')
def add_sample_data():
    if 'user' not in session or session['role'] != 'teacher':
        flash("Please login as teacher first.", "warning")
        return redirect(url_for('login'))

    teacher = session['user']
    
    # Add sample courses if they don't exist
    sample_courses = [
        {'name': 'Data Science', 'teacher': teacher},
        {'name': 'Web Development', 'teacher': teacher},
        {'name': 'Machine Learning', 'teacher': teacher}
    ]
    
    for course in sample_courses:
        if not courses_collection.find_one({'name': course['name'], 'teacher': teacher}):
            courses_collection.insert_one(course)
    
    # Add sample assignments if they don't exist
    sample_assignments = [
        {
            'title': 'Data Analysis Project',
            'course': 'Data Science',
            'due_date': datetime.strptime('2024-12-15', '%Y-%m-%d'),
            'teacher': teacher,
            'status': 'pending'
        },
        {
            'title': 'Web App Development',
            'course': 'Web Development',
            'due_date': datetime.strptime('2024-12-20', '%Y-%m-%d'),
            'teacher': teacher,
            'status': 'pending'
        },
        {
            'title': 'ML Model Implementation',
            'course': 'Machine Learning',
            'due_date': datetime.strptime('2024-12-25', '%Y-%m-%d'),
            'teacher': teacher,
            'status': 'pending'
        }
    ]
    
    for assignment in sample_assignments:
        if not assignments_collection.find_one({'title': assignment['title'], 'teacher': teacher}):
            assignments_collection.insert_one(assignment)
    
    # Add sample students if they don't exist
    sample_students = [
        {'username': 'john_doe', 'name': 'John Doe', 'role': 'student', 'password': generate_password_hash('123456')},
        {'username': 'jane_smith', 'name': 'Jane Smith', 'role': 'student', 'password': generate_password_hash('123456')},
        {'username': 'bob_wilson', 'name': 'Bob Wilson', 'role': 'student', 'password': generate_password_hash('123456')}
    ]
    
    for student in sample_students:
        if not users_collection.find_one({'username': student['username']}):
            users_collection.insert_one(student)
    
    # Add sample attendance records
    sample_attendance = [
        {'student': 'john_doe', 'course': 'Data Science', 'status': 'Present', 'date': '2024-12-01'},
        {'student': 'jane_smith', 'course': 'Data Science', 'status': 'Present', 'date': '2024-12-01'},
        {'student': 'bob_wilson', 'course': 'Data Science', 'status': 'Absent', 'date': '2024-12-01'},
        {'student': 'john_doe', 'course': 'Web Development', 'status': 'Present', 'date': '2024-12-02'},
        {'student': 'jane_smith', 'course': 'Web Development', 'status': 'Present', 'date': '2024-12-02'},
        {'student': 'bob_wilson', 'course': 'Web Development', 'status': 'Present', 'date': '2024-12-02'}
    ]
    
    for att in sample_attendance:
        if not attendance_collection.find_one({'student': att['student'], 'course': att['course'], 'date': att['date']}):
            attendance_collection.insert_one(att)
    
    flash("Sample data added successfully!", "success")
    return redirect(url_for('teacher_dashboard'))


# ---------------------- ADVANCED FEATURES ----------------------

@app.route('/api/ai/plagiarism-check', methods=['POST'])
def plagiarism_check():
    """Check assignment for plagiarism using AI"""
    if 'user' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    
    if not ai_analytics:
        return jsonify({'error': 'AI features not available'}), 503
    
    if limiter:
        @limiter.limit("10 per minute")
        def limited_check():
            pass
    
    if request.method == 'POST':
        text = request.form.get('text', '')
        if not text:
            return jsonify({'error': 'Text required'}), 400
        
        result = ai_analytics.detect_plagiarism(text)
        return jsonify(result)

@app.route('/api/ai/auto-grade', methods=['POST'])
def auto_grade():
    """Auto-grade assignment using AI"""
    if 'user' not in session or session['role'] != 'teacher':
        return jsonify({'error': 'Teacher access required'}), 403
    
    if not ai_analytics:
        return jsonify({'error': 'AI features not available'}), 503
    
    if request.method == 'POST':
        text = request.form.get('text', '')
        max_score = float(request.form.get('max_score', 100))
        min_words = int(request.form.get('min_words', 500))
        
        rubric = {'max_score': max_score, 'min_words': min_words}
        result = ai_analytics.auto_grade_assignment(text, rubric)
        return jsonify(result)

@app.route('/api/ai/student-prediction/<student_id>')
def student_prediction(student_id):
    """Get AI-powered student performance prediction"""
    if 'user' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    
    # Check permissions
    if session['role'] != 'teacher' and session['user'] != student_id:
        return jsonify({'error': 'Access denied'}), 403
    
    prediction = ai_analytics.predict_student_performance(student_id)
    return jsonify(prediction)

@app.route('/api/ai/recommendations/<student_id>')
def student_recommendations(student_id):
    """Get AI-powered recommendations for student"""
    if 'user' not in session or session['user'] != student_id:
        return jsonify({'error': 'Access denied'}), 403
    
    recommendations = ai_analytics.generate_smart_recommendations(student_id)
    return jsonify({'recommendations': recommendations})

@app.route('/api/ai/cluster-analysis')
def cluster_analysis():
    """Get student cluster analysis"""
    if 'user' not in session or session['role'] != 'teacher':
        return jsonify({'error': 'Teacher access required'}), 403
    
    clusters = ai_analytics.cluster_students() if ai_analytics else []
    return jsonify(clusters)

@app.route('/setup-2fa')
def setup_2fa():
    """Setup 2FA for current user"""
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))
    
    username = session['user']
    user = users_collection.find_one({'username': username})
    
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for('login'))
    
    # Generate 2FA secret
    secret = AdvancedAuth.generate_2fa_secret()
    qr_code = AdvancedAuth.generate_2fa_qr_code(username, secret)
    
    # Store temporary secret
    users_collection.update_one(
        {'username': username},
        {'$set': {'two_fa_secret_temp': secret}}
    )
    
    return render_template('setup_2fa.html', qr_code=qr_code, secret=secret)

@app.route('/verify-2fa', methods=['POST'])
def verify_2fa():
    """Verify 2FA setup"""
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))
    
    username = session['user']
    token = request.form.get('token')
    
    if not token:
        flash("Token required.", "danger")
        return redirect(url_for('setup_2fa'))
    
    user = users_collection.find_one({'username': username})
    if not user or not user.get('two_fa_secret_temp'):
        flash("2FA setup not initiated.", "danger")
        return redirect(url_for('setup_2fa'))
    
    # Verify token
    if not AdvancedAuth.verify_2fa_token(user['two_fa_secret_temp'], token):
        flash("Invalid token.", "danger")
        return redirect(url_for('setup_2fa'))
    
    # Enable 2FA
    users_collection.update_one(
        {'username': username},
        {
            '$set': {
                'two_fa_enabled': True,
                'two_fa_secret': user['two_fa_secret_temp']
            },
            '$unset': {'two_fa_secret_temp': ''}
        }
    )
    
    flash("2FA enabled successfully!", "success")
    return redirect(url_for('student_dashboard' if session['role'] == 'student' else 'teacher_dashboard'))

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Handle password reset requests"""
    if request.method == 'POST':
        email = request.form.get('email')
        if not email:
            flash("Email required.", "danger")
            return render_template('forgot_password.html')
        
        user = users_collection.find_one({'email': email})
        if user:
            # Generate reset token
            reset_token = AdvancedAuth.generate_password_reset_token()
            AdvancedAuth.store_password_reset_token(email, reset_token)
            
            # Send reset email
            AdvancedAuth.send_password_reset_email(email, reset_token)
        
        # Always show success to prevent email enumeration
        flash("If the email exists, a reset link has been sent.", "info")
        return redirect(url_for('login'))
    
    return render_template('forgot_password.html')

@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    """Handle password reset"""
    token = request.args.get('token')
    if not token:
        flash("Invalid reset link.", "danger")
        return redirect(url_for('login'))
    
    # Verify token
    email = AdvancedAuth.verify_password_reset_token(token)
    if not email:
        flash("Invalid or expired reset link.", "danger")
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if not new_password or not confirm_password:
            flash("All fields required.", "danger")
            return render_template('reset_password.html', token=token)
        
        if new_password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template('reset_password.html', token=token)
        
        # Check password strength
        strength_score = AdvancedAuth.check_password_strength(new_password)
        if strength_score < 50:
            flash("Password too weak. Please use a stronger password.", "danger")
            return render_template('reset_password.html', token=token)
        
        # Update password
        users_collection.update_one(
            {'email': email},
            {'$set': {'password': generate_password_hash(new_password)}}
        )
        
        flash("Password reset successfully!", "success")
        return redirect(url_for('login'))
    
    return render_template('reset_password.html', token=token)

@app.route('/live-chat')
def live_chat():
    """Live chat interface"""
    if 'user' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))
    
    # Get available users for chat
    if session['role'] == 'teacher':
        chat_users = list(users_collection.find({'role': 'student'}))
    else:
        chat_users = list(users_collection.find({'role': 'teacher'}))
    
    return render_template('live_chat.html', chat_users=chat_users)

@app.route('/advanced-analytics')
def advanced_analytics():
    """Advanced analytics dashboard"""
    if 'user' not in session or session['role'] != 'teacher':
        flash("Teacher access required.", "warning")
        return redirect(url_for('login'))
    
    # Get comprehensive analytics
    teacher = session['user']
    courses = list(courses_collection.find({'teacher': teacher}))
    
    # Course performance analytics
    course_analytics = []
    for course in courses:
        course_name = course['name']
        assignments = list(assignments_collection.find({'course': course_name, 'teacher': teacher}))
        grades = list(grades_collection.find({'graded_by': teacher}))
        
        # Calculate course statistics
        course_grades = [g for g in grades if any(a['_id'] == g['assignment_id'] for a in assignments)]
        avg_grade = sum(g['grade'] for g in course_grades) / len(course_grades) if course_grades else 0
        
        # Attendance analytics
        attendance_records = list(attendance_collection.find({'course': course_name}))
        attendance_rate = len([a for a in attendance_records if a['status'] == 'Present']) / len(attendance_records) if attendance_records else 0
        
        course_analytics.append({
            'name': course_name,
            'avg_grade': round(avg_grade, 2),
            'attendance_rate': round(attendance_rate * 100, 2),
            'total_assignments': len(assignments),
            'total_grades': len(course_grades)
        })
    
    # Student cluster analysis
    clusters = ai_analytics.cluster_students() if ai_analytics else []
    
    return render_template('advanced_analytics.html', 
                         course_analytics=course_analytics,
                         clusters=clusters)

# ---------------------- ERROR HANDLERS ----------------------

@app.errorhandler(404)
def not_found_error(error):
    return render_template('error.html', 
                         error_code=404, 
                         error_message="Page not found"), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('error.html', 
                         error_code=500, 
                         error_message="Internal server error"), 500

@app.errorhandler(429)
def ratelimit_error(error):
    return render_template('error.html', 
                         error_code=429, 
                         error_message="Too many requests. Please try again later."), 429

# ---------------------- RUN APP ----------------------
if __name__ == "__main__":
    print("\n" + "="*60)
    print("ADVANCED STUDENT MANAGEMENT SYSTEM")
    print("="*60)
    print("Ready for Teachers and Students!")
    print("Access your system at: http://localhost:5000")
    print("Mobile-friendly with PWA support")
    print("Secure with advanced authentication")
    print("AI-powered features included")
    print("="*60)
    print("First time? Register as a teacher to get started!")
    print("="*60 + "\n")
    
    # Run with SocketIO support if available, otherwise run normally
    if socketio:
        socketio.run(app, debug=True, host='127.0.0.1', port=5000, allow_unsafe_werkzeug=True)
    else:
        app.run(debug=True, host='127.0.0.1', port=5000)
