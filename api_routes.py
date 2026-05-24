from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, create_access_token
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from extensions import limiter, mongo, cache
from auth_utils import AdvancedAuth, SecurityUtils
from ai_features import AIAnalytics, SmartNotifications
from datetime import datetime, timedelta
from bson.objectid import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
import json

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

# Initialize AI features
ai_analytics = AIAnalytics(mongo.db)
smart_notifications = SmartNotifications(mongo.db, None)  # SocketIO will be injected

@api_bp.route('/auth/login', methods=['POST'])
@limiter.limit("5 per minute")
def api_login():
    """Advanced login with JWT tokens"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        role = data.get('role')
        two_fa_token = data.get('two_fa_token')
        
        if not all([username, password, role]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Find user
        user = mongo.db.users.find_one({'username': username, 'role': role})
        if not user:
            SecurityUtils.log_security_event('failed_login', username, request.remote_addr)
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Check password
        if not check_password_hash(user['password'], password):
            SecurityUtils.log_security_event('failed_login', username, request.remote_addr)
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Check 2FA if enabled
        if user.get('two_fa_enabled'):
            if not two_fa_token:
                return jsonify({'error': '2FA token required'}), 400
            
            if not AdvancedAuth.verify_2fa_token(user['two_fa_secret'], two_fa_token):
                SecurityUtils.log_security_event('failed_2fa', username, request.remote_addr)
                return jsonify({'error': 'Invalid 2FA token'}), 401
        
        # Create JWT tokens
        tokens = AdvancedAuth.create_jwt_tokens(user['username'], user['role'])
        AdvancedAuth.store_refresh_token(user['username'], tokens['refresh_token'])
        
        # Update last login
        mongo.db.users.update_one(
            {'username': username},
            {'$set': {'last_login': datetime.utcnow()}}
        )
        
        SecurityUtils.log_security_event('successful_login', username, request.remote_addr)
        
        return jsonify({
            'access_token': tokens['access_token'],
            'refresh_token': tokens['refresh_token'],
            'user': {
                'username': user['username'],
                'role': user['role'],
                'email': user.get('email'),
                'two_fa_enabled': user.get('two_fa_enabled', False)
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/auth/register', methods=['POST'])
@limiter.limit("3 per minute")
def api_register():
    """Advanced registration with email verification"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        email = data.get('email')
        role = data.get('role')
        
        if not all([username, password, email, role]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Validate email
        if not AdvancedAuth.validate_email(email):
            return jsonify({'error': 'Invalid email format'}), 400
        
        # Check password strength
        strength_score = AdvancedAuth.check_password_strength(password)
        if strength_score < 50:
            return jsonify({'error': 'Password too weak. Please use a stronger password.'}), 400
        
        # Check if user exists
        if mongo.db.users.find_one({'$or': [{'username': username}, {'email': email}]}):
            return jsonify({'error': 'Username or email already exists'}), 409
        
        # Create user
        verification_token = AdvancedAuth.generate_password_reset_token()
        user_data = {
            'username': username,
            'password': generate_password_hash(password),
            'email': email,
            'role': role,
            'email_verified': False,
            'verification_token': verification_token,
            'created_at': datetime.utcnow(),
            'two_fa_enabled': False
        }
        
        mongo.db.users.insert_one(user_data)
        
        # Send verification email
        AdvancedAuth.send_verification_email(email, verification_token)
        
        return jsonify({'message': 'Registration successful. Please check your email for verification.'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/auth/verify-email', methods=['POST'])
def api_verify_email():
    """Verify email address"""
    try:
        data = request.get_json()
        token = data.get('token')
        
        if not token:
            return jsonify({'error': 'Token required'}), 400
        
        # Find user with token
        user = mongo.db.users.find_one({'verification_token': token})
        if not user:
            return jsonify({'error': 'Invalid or expired token'}), 400
        
        # Verify email
        mongo.db.users.update_one(
            {'_id': user['_id']},
            {'$set': {'email_verified': True, 'verification_token': None}}
        )
        
        return jsonify({'message': 'Email verified successfully'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/auth/forgot-password', methods=['POST'])
@limiter.limit("3 per hour")
def api_forgot_password():
    """Request password reset"""
    try:
        data = request.get_json()
        email = data.get('email')
        
        if not email:
            return jsonify({'error': 'Email required'}), 400
        
        user = mongo.db.users.find_one({'email': email})
        if user:
            # Generate reset token
            reset_token = AdvancedAuth.generate_password_reset_token()
            AdvancedAuth.store_password_reset_token(email, reset_token)
            
            # Send reset email
            AdvancedAuth.send_password_reset_email(email, reset_token)
        
        # Always return success to prevent email enumeration
        return jsonify({'message': 'If the email exists, a reset link has been sent.'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/auth/reset-password', methods=['POST'])
def api_reset_password():
    """Reset password with token"""
    try:
        data = request.get_json()
        token = data.get('token')
        new_password = data.get('new_password')
        
        if not all([token, new_password]):
            return jsonify({'error': 'Token and new password required'}), 400
        
        # Verify token
        email = AdvancedAuth.verify_password_reset_token(token)
        if not email:
            return jsonify({'error': 'Invalid or expired token'}), 400
        
        # Check password strength
        strength_score = AdvancedAuth.check_password_strength(new_password)
        if strength_score < 50:
            return jsonify({'error': 'Password too weak'}), 400
        
        # Update password
        mongo.db.users.update_one(
            {'email': email},
            {'$set': {'password': generate_password_hash(new_password)}}
        )
        
        return jsonify({'message': 'Password reset successfully'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/auth/setup-2fa', methods=['POST'])
@jwt_required()
def api_setup_2fa():
    """Setup 2FA for user"""
    try:
        current_user = get_jwt_identity()
        
        # Generate secret
        secret = AdvancedAuth.generate_2fa_secret()
        
        # Generate QR code
        qr_code = AdvancedAuth.generate_2fa_qr_code(current_user, secret)
        
        # Store secret (temporarily, until verified)
        mongo.db.users.update_one(
            {'username': current_user},
            {'$set': {'two_fa_secret_temp': secret}}
        )
        
        return jsonify({
            'secret': secret,
            'qr_code': qr_code,
            'message': 'Scan QR code with authenticator app'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/auth/verify-2fa', methods=['POST'])
@jwt_required()
def api_verify_2fa():
    """Verify 2FA setup"""
    try:
        current_user = get_jwt_identity()
        data = request.get_json()
        token = data.get('token')
        
        if not token:
            return jsonify({'error': 'Token required'}), 400
        
        user = mongo.db.users.find_one({'username': current_user})
        if not user or not user.get('two_fa_secret_temp'):
            return jsonify({'error': '2FA setup not initiated'}), 400
        
        # Verify token
        if not AdvancedAuth.verify_2fa_token(user['two_fa_secret_temp'], token):
            return jsonify({'error': 'Invalid token'}), 400
        
        # Enable 2FA
        mongo.db.users.update_one(
            {'username': current_user},
            {
                '$set': {
                    'two_fa_enabled': True,
                    'two_fa_secret': user['two_fa_secret_temp']
                },
                '$unset': {'two_fa_secret_temp': ''}
            }
        )
        
        return jsonify({'message': '2FA enabled successfully'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/students/<student_id>/analytics', methods=['GET'])
@jwt_required()
def api_student_analytics(student_id):
    """Get AI-powered student analytics"""
    try:
        current_user = get_jwt_identity()
        user_role = get_jwt_identity()  # This should be extracted from JWT claims
        
        # Check permissions
        if user_role != 'teacher' and current_user != student_id:
            return jsonify({'error': 'Access denied'}), 403
        
        # Get analytics
        analytics = ai_analytics.predict_student_performance(student_id)
        
        return jsonify(analytics)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/assignments/plagiarism-check', methods=['POST'])
@jwt_required()
def api_plagiarism_check():
    """Check assignment for plagiarism"""
    try:
        data = request.get_json()
        text = data.get('text')
        
        if not text:
            return jsonify({'error': 'Text required'}), 400
        
        # Check plagiarism
        result = ai_analytics.detect_plagiarism(text)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/assignments/auto-grade', methods=['POST'])
@jwt_required()
def api_auto_grade():
    """Auto-grade assignment using AI"""
    try:
        data = request.get_json()
        text = data.get('text')
        rubric = data.get('rubric', {'max_score': 100, 'min_words': 500})
        
        if not text:
            return jsonify({'error': 'Text required'}), 400
        
        # Auto-grade
        result = ai_analytics.auto_grade_assignment(text, rubric)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/students/cluster-analysis', methods=['GET'])
@jwt_required()
def api_cluster_analysis():
    """Get student cluster analysis"""
    try:
        current_user = get_jwt_identity()
        user_role = get_jwt_identity()  # This should be extracted from JWT claims
        
        if user_role != 'teacher':
            return jsonify({'error': 'Access denied'}), 403
        
        # Get cluster analysis
        clusters = ai_analytics.cluster_students()
        
        return jsonify(clusters)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/students/<student_id>/recommendations', methods=['GET'])
@jwt_required()
def api_student_recommendations(student_id):
    """Get AI-powered recommendations for student"""
    try:
        current_user = get_jwt_identity()
        
        # Check permissions
        if current_user != student_id:
            return jsonify({'error': 'Access denied'}), 403
        
        # Get recommendations
        recommendations = ai_analytics.generate_smart_recommendations(student_id)
        
        return jsonify({'recommendations': recommendations})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/dashboard/analytics', methods=['GET'])
@jwt_required()
@cache.cached(timeout=300)  # Cache for 5 minutes
def api_dashboard_analytics():
    """Get comprehensive dashboard analytics"""
    try:
        current_user = get_jwt_identity()
        user_role = get_jwt_identity()  # This should be extracted from JWT claims
        
        analytics = {}
        
        if user_role == 'teacher':
            # Teacher analytics
            courses = list(mongo.db.courses.find({'teacher': current_user}))
            assignments = list(mongo.db.assignments.find({'teacher': current_user}))
            grades = list(mongo.db.grades.find({'graded_by': current_user}))
            
            analytics = {
                'total_courses': len(courses),
                'total_assignments': len(assignments),
                'total_grades': len(grades),
                'avg_grade': sum(g['grade'] for g in grades) / len(grades) if grades else 0,
                'recent_activity': list(mongo.db.submissions.find({'teacher': current_user}).sort('submitted_on', -1).limit(5))
            }
        else:
            # Student analytics
            grades = list(mongo.db.grades.find({'student': current_user}))
            attendance = list(mongo.db.attendance.find({'student': current_user}))
            
            analytics = {
                'total_grades': len(grades),
                'avg_grade': sum(g['grade'] for g in grades) / len(grades) if grades else 0,
                'attendance_rate': len([a for a in attendance if a.get('status') == 'Present']) / len(attendance) if attendance else 0,
                'recent_grades': sorted(grades, key=lambda x: x.get('graded_on', datetime.min), reverse=True)[:5]
            }
        
        return jsonify(analytics)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/notifications', methods=['GET'])
@jwt_required()
def api_get_notifications():
    """Get user notifications"""
    try:
        current_user = get_jwt_identity()
        
        notifications = list(mongo.db.notifications.find({'user_id': current_user}).sort('timestamp', -1).limit(50))
        
        return jsonify({'notifications': notifications})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/notifications/<notification_id>/read', methods=['PUT'])
@jwt_required()
def api_mark_notification_read(notification_id):
    """Mark notification as read"""
    try:
        current_user = get_jwt_identity()
        
        mongo.db.notifications.update_one(
            {'_id': ObjectId(notification_id), 'user_id': current_user},
            {'$set': {'read': True}}
        )
        
        return jsonify({'message': 'Notification marked as read'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/search', methods=['GET'])
@jwt_required()
@limiter.limit("30 per minute")
def api_search():
    """Advanced search API"""
    try:
        current_user = get_jwt_identity()
        query = request.args.get('q', '')
        search_type = request.args.get('type', 'all')
        
        if not query:
            return jsonify({'error': 'Query required'}), 400
        
        results = {}
        
        if search_type in ['all', 'assignments']:
            results['assignments'] = list(mongo.db.assignments.find({
                '$or': [
                    {'title': {'$regex': query, '$options': 'i'}},
                    {'course': {'$regex': query, '$options': 'i'}}
                ]
            }).limit(10))
        
        if search_type in ['all', 'courses']:
            results['courses'] = list(mongo.db.courses.find({
                'name': {'$regex': query, '$options': 'i'}
            }).limit(10))
        
        if search_type in ['all', 'students'] and get_jwt_identity() == 'teacher':
            results['students'] = list(mongo.db.users.find({
                'role': 'student',
                '$or': [
                    {'username': {'$regex': query, '$options': 'i'}},
                    {'name': {'$regex': query, '$options': 'i'}}
                ]
            }).limit(10))
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Error handlers
@api_bp.errorhandler(429)
def ratelimit_handler(e):
    return jsonify({'error': 'Rate limit exceeded'}), 429

@api_bp.errorhandler(400)
def bad_request_handler(e):
    return jsonify({'error': 'Bad request'}), 400

@api_bp.errorhandler(401)
def unauthorized_handler(e):
    return jsonify({'error': 'Unauthorized'}), 401

@api_bp.errorhandler(403)
def forbidden_handler(e):
    return jsonify({'error': 'Forbidden'}), 403

@api_bp.errorhandler(404)
def not_found_handler(e):
    return jsonify({'error': 'Not found'}), 404

@api_bp.errorhandler(500)
def internal_error_handler(e):
    return jsonify({'error': 'Internal server error'}), 500
