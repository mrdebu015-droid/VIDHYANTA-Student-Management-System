from flask_socketio import emit, join_room, leave_room, disconnect
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from extensions import socketio, mongo
from auth_utils import SecurityUtils
from ai_features import SmartNotifications
from datetime import datetime
from bson.objectid import ObjectId
from flask import request
import json

# Initialize smart notifications
smart_notifications = SmartNotifications(mongo.db, socketio)

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    try:
        # Get token from query string
        token = request.args.get('token')
        if not token:
            raise Exception("Authentication required")
            
        current_user = get_jwt_identity()
        claims = get_jwt()
        user_role = claims.get('role', 'student')  # Default to student if role not found
        
        # Join user-specific room
        join_room(current_user)
        
        # Join role-specific room
        join_room(f"{user_role}_room")
        
        # Log connection
        SecurityUtils.log_security_event('websocket_connect', current_user, request.remote_addr)
        
        emit('connected', {'message': 'Connected successfully', 'user': current_user})
        
    except Exception as e:
        emit('error', {'message': str(e)})
        disconnect()

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    try:
        current_user = get_jwt_identity()
        if current_user:
            SecurityUtils.log_security_event('websocket_disconnect', current_user, request.remote_addr)
    except:
        pass

@socketio.on('join_course')
@jwt_required()
def handle_join_course(data):
    """Join a course room for real-time updates"""
    try:
        current_user = get_jwt_identity()
        course_id = data.get('course_id')
        
        if not course_id:
            emit('error', {'message': 'Course ID required'})
            return
        
        # Verify user has access to course
        course = mongo.db.courses.find_one({'_id': ObjectId(course_id)})
        if not course:
            emit('error', {'message': 'Course not found'})
            return
        
        # Check if user is enrolled or teaching the course
        user_role = get_jwt_identity()  # This should be extracted from JWT claims
        if user_role == 'student':
            # Check if student is enrolled (you might have an enrollment collection)
            pass
        elif user_role == 'teacher':
            if course.get('teacher') != current_user:
                emit('error', {'message': 'Access denied'})
                return
        
        # Join course room
        join_room(f"course_{course_id}")
        emit('joined_course', {'course_id': course_id, 'message': 'Joined course room'})
        
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('leave_course')
@jwt_required()
def handle_leave_course(data):
    """Leave a course room"""
    try:
        course_id = data.get('course_id')
        if course_id:
            leave_room(f"course_{course_id}")
            emit('left_course', {'course_id': course_id, 'message': 'Left course room'})
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('send_message')
@jwt_required()
def handle_send_message(data):
    """Send real-time message"""
    try:
        current_user = get_jwt_identity()
        recipient = data.get('recipient')
        message = data.get('message')
        message_type = data.get('type', 'chat')
        
        if not all([recipient, message]):
            emit('error', {'message': 'Recipient and message required'})
            return
        
        # Sanitize message
        message = SecurityUtils.sanitize_input(message)
        
        # Create message document
        message_doc = {
            'sender': current_user,
            'recipient': recipient,
            'message': message,
            'type': message_type,
            'timestamp': datetime.utcnow(),
            'read': False
        }
        
        # Store in database
        mongo.db.messages.insert_one(message_doc)
        
        # Send to recipient
        emit('new_message', message_doc, room=recipient)
        
        # Send confirmation to sender
        emit('message_sent', {'message': 'Message sent successfully'})
        
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('typing')
@jwt_required()
def handle_typing(data):
    """Handle typing indicator"""
    try:
        current_user = get_jwt_identity()
        recipient = data.get('recipient')
        is_typing = data.get('is_typing', False)
        
        if recipient:
            emit('user_typing', {
                'user': current_user,
                'is_typing': is_typing
            }, room=recipient)
        
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('assignment_submitted')
@jwt_required()
def handle_assignment_submitted(data):
    """Handle assignment submission notification"""
    try:
        current_user = get_jwt_identity()
        assignment_id = data.get('assignment_id')
        teacher = data.get('teacher')
        
        if not all([assignment_id, teacher]):
            emit('error', {'message': 'Assignment ID and teacher required'})
            return
        
        # Notify teacher
        notification_data = {
            'type': 'assignment_submitted',
            'student': current_user,
            'assignment_id': assignment_id,
            'message': f'{current_user} submitted an assignment',
            'timestamp': datetime.utcnow()
        }
        
        emit('assignment_notification', notification_data, room=teacher)
        
        # Store notification
        mongo.db.notifications.insert_one({
            'user_id': teacher,
            'type': 'assignment_submitted',
            'data': notification_data,
            'timestamp': datetime.utcnow(),
            'read': False
        })
        
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('grade_posted')
@jwt_required()
def handle_grade_posted(data):
    """Handle grade posting notification"""
    try:
        current_user = get_jwt_identity()
        student = data.get('student')
        assignment_id = data.get('assignment_id')
        grade = data.get('grade')
        
        if not all([student, assignment_id, grade]):
            emit('error', {'message': 'Student, assignment ID, and grade required'})
            return
        
        # Notify student
        notification_data = {
            'type': 'grade_posted',
            'teacher': current_user,
            'assignment_id': assignment_id,
            'grade': grade,
            'message': f'Your assignment has been graded: {grade}',
            'timestamp': datetime.utcnow()
        }
        
        emit('grade_notification', notification_data, room=student)
        
        # Store notification
        mongo.db.notifications.insert_one({
            'user_id': student,
            'type': 'grade_posted',
            'data': notification_data,
            'timestamp': datetime.utcnow(),
            'read': False
        })
        
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('attendance_marked')
@jwt_required()
def handle_attendance_marked(data):
    """Handle attendance marking notification"""
    try:
        current_user = get_jwt_identity()
        student = data.get('student')
        course = data.get('course')
        status = data.get('status')
        
        if not all([student, course, status]):
            emit('error', {'message': 'Student, course, and status required'})
            return
        
        # Notify student
        notification_data = {
            'type': 'attendance_marked',
            'teacher': current_user,
            'course': course,
            'status': status,
            'message': f'Your attendance for {course} has been marked as {status}',
            'timestamp': datetime.utcnow()
        }
        
        emit('attendance_notification', notification_data, room=student)
        
        # Store notification
        mongo.db.notifications.insert_one({
            'user_id': student,
            'type': 'attendance_marked',
            'data': notification_data,
            'timestamp': datetime.utcnow(),
            'read': False
        })
        
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('announcement')
@jwt_required()
def handle_announcement(data):
    """Handle announcement broadcast"""
    try:
        current_user = get_jwt_identity()
        user_role = get_jwt_identity()  # This should be extracted from JWT claims
        
        if user_role != 'teacher':
            emit('error', {'message': 'Only teachers can make announcements'})
            return
        
        message = data.get('message')
        target_audience = data.get('target', 'all')  # 'all', 'students', 'course_id'
        
        if not message:
            emit('error', {'message': 'Message required'})
            return
        
        # Sanitize message
        message = SecurityUtils.sanitize_input(message)
        
        announcement_data = {
            'type': 'announcement',
            'sender': current_user,
            'message': message,
            'timestamp': datetime.utcnow()
        }
        
        # Broadcast to target audience
        if target_audience == 'all':
            emit('announcement', announcement_data, room='student_room')
        elif target_audience == 'students':
            emit('announcement', announcement_data, room='student_room')
        else:
            # Specific course
            emit('announcement', announcement_data, room=f"course_{target_audience}")
        
        # Store announcement
        mongo.db.announcements.insert_one({
            'sender': current_user,
            'message': message,
            'target': target_audience,
            'timestamp': datetime.utcnow()
        })
        
        emit('announcement_sent', {'message': 'Announcement sent successfully'})
        
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('request_help')
@jwt_required()
def handle_request_help(data):
    """Handle help request from student"""
    try:
        current_user = get_jwt_identity()
        user_role = get_jwt_identity()  # This should be extracted from JWT claims
        
        if user_role != 'student':
            emit('error', {'message': 'Only students can request help'})
            return
        
        course = data.get('course')
        question = data.get('question')
        
        if not all([course, question]):
            emit('error', {'message': 'Course and question required'})
            return
        
        # Find course teacher
        course_doc = mongo.db.courses.find_one({'name': course})
        if not course_doc:
            emit('error', {'message': 'Course not found'})
            return
        
        teacher = course_doc.get('teacher')
        
        # Notify teacher
        help_request_data = {
            'type': 'help_request',
            'student': current_user,
            'course': course,
            'question': question,
            'timestamp': datetime.utcnow()
        }
        
        emit('help_request', help_request_data, room=teacher)
        
        # Store help request
        mongo.db.help_requests.insert_one({
            'student': current_user,
            'teacher': teacher,
            'course': course,
            'question': question,
            'status': 'pending',
            'timestamp': datetime.utcnow()
        })
        
        emit('help_requested', {'message': 'Help request sent to teacher'})
        
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('respond_to_help')
@jwt_required()
def handle_respond_to_help(data):
    """Handle teacher response to help request"""
    try:
        current_user = get_jwt_identity()
        user_role = get_jwt_identity()  # This should be extracted from JWT claims
        
        if user_role != 'teacher':
            emit('error', {'message': 'Only teachers can respond to help requests'})
            return
        
        request_id = data.get('request_id')
        response = data.get('response')
        
        if not all([request_id, response]):
            emit('error', {'message': 'Request ID and response required'})
            return
        
        # Find help request
        help_request = mongo.db.help_requests.find_one({'_id': ObjectId(request_id)})
        if not help_request:
            emit('error', {'message': 'Help request not found'})
            return
        
        student = help_request.get('student')
        
        # Send response to student
        response_data = {
            'type': 'help_response',
            'teacher': current_user,
            'response': response,
            'timestamp': datetime.utcnow()
        }
        
        emit('help_response', response_data, room=student)
        
        # Update help request
        mongo.db.help_requests.update_one(
            {'_id': ObjectId(request_id)},
            {'$set': {'response': response, 'status': 'responded', 'responded_at': datetime.utcnow()}}
        )
        
        emit('help_responded', {'message': 'Response sent to student'})
        
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('live_quiz')
@jwt_required()
def handle_live_quiz(data):
    """Handle live quiz functionality"""
    try:
        current_user = get_jwt_identity()
        user_role = get_jwt_identity()  # This should be extracted from JWT claims
        
        if user_role != 'teacher':
            emit('error', {'message': 'Only teachers can conduct live quizzes'})
            return
        
        action = data.get('action')  # 'start', 'next_question', 'end'
        question = data.get('question')
        options = data.get('options', [])
        course_id = data.get('course_id')
        
        if action == 'start':
            # Start live quiz
            quiz_data = {
                'type': 'quiz_start',
                'teacher': current_user,
                'course_id': course_id,
                'timestamp': datetime.utcnow()
            }
            emit('live_quiz', quiz_data, room=f"course_{course_id}")
            
        elif action == 'next_question':
            # Send next question
            question_data = {
                'type': 'quiz_question',
                'question': question,
                'options': options,
                'timestamp': datetime.utcnow()
            }
            emit('live_quiz', question_data, room=f"course_{course_id}")
            
        elif action == 'end':
            # End quiz
            end_data = {
                'type': 'quiz_end',
                'timestamp': datetime.utcnow()
            }
            emit('live_quiz', end_data, room=f"course_{course_id}")
        
    except Exception as e:
        emit('error', {'message': str(e)})

@socketio.on('quiz_answer')
@jwt_required()
def handle_quiz_answer(data):
    """Handle student quiz answer"""
    try:
        current_user = get_jwt_identity()
        user_role = get_jwt_identity()  # This should be extracted from JWT claims
        
        if user_role != 'student':
            emit('error', {'message': 'Only students can answer quiz questions'})
            return
        
        answer = data.get('answer')
        question_id = data.get('question_id')
        
        if not all([answer, question_id]):
            emit('error', {'message': 'Answer and question ID required'})
            return
        
        # Store answer
        mongo.db.quiz_answers.insert_one({
            'student': current_user,
            'question_id': question_id,
            'answer': answer,
            'timestamp': datetime.utcnow()
        })
        
        emit('answer_submitted', {'message': 'Answer submitted successfully'})
        
    except Exception as e:
        emit('error', {'message': str(e)})

# Error handling
@socketio.on_error_default
def default_error_handler(e):
    """Default error handler for SocketIO events"""
    emit('error', {'message': 'An error occurred'})
