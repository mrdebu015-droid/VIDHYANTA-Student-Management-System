import pyotp
import qrcode
import io
import base64
from datetime import datetime, timedelta
from flask import current_app
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from flask_mail import Message
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import mail, redis_client
import secrets
import string

class AdvancedAuth:
    @staticmethod
    def generate_2fa_secret():
        """Generate a secret key for 2FA"""
        return pyotp.random_base32()
    
    @staticmethod
    def generate_2fa_qr_code(username, secret):
        """Generate QR code for 2FA setup"""
        totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
            name=username,
            issuer_name="Student Management System"
        )
        
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(totp_uri)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64 for embedding in HTML
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
    
    @staticmethod
    def verify_2fa_token(secret, token):
        """Verify 2FA token"""
        totp = pyotp.TOTP(secret)
        return totp.verify(token, valid_window=1)
    
    @staticmethod
    def generate_password_reset_token():
        """Generate secure password reset token"""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def store_password_reset_token(email, token):
        """Store password reset token in Redis with expiration"""
        redis_client.setex(f"password_reset:{token}", 3600, email)  # 1 hour expiration
    
    @staticmethod
    def verify_password_reset_token(token):
        """Verify and retrieve email from password reset token"""
        email = redis_client.get(f"password_reset:{token}")
        if email:
            redis_client.delete(f"password_reset:{token}")
            return email.decode('utf-8')
        return None
    
    @staticmethod
    def send_password_reset_email(email, token):
        """Send password reset email"""
        reset_url = f"{current_app.config.get('FRONTEND_URL', 'http://localhost:5000')}/reset-password?token={token}"
        
        msg = Message(
            subject='Password Reset Request',
            recipients=[email],
            html=f"""
            <h2>Password Reset Request</h2>
            <p>You requested a password reset for your Student Management System account.</p>
            <p>Click the link below to reset your password:</p>
            <a href="{reset_url}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Reset Password</a>
            <p>This link will expire in 1 hour.</p>
            <p>If you didn't request this, please ignore this email.</p>
            """
        )
        mail.send(msg)
    
    @staticmethod
    def send_verification_email(email, token):
        """Send email verification"""
        verify_url = f"{current_app.config.get('FRONTEND_URL', 'http://localhost:5000')}/verify-email?token={token}"
        
        msg = Message(
            subject='Verify Your Email Address',
            recipients=[email],
            html=f"""
            <h2>Welcome to Student Management System!</h2>
            <p>Please verify your email address by clicking the link below:</p>
            <a href="{verify_url}" style="background-color: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Verify Email</a>
            <p>This link will expire in 24 hours.</p>
            """
        )
        mail.send(msg)
    
    @staticmethod
    def generate_secure_password(length=12):
        """Generate a secure random password"""
        characters = string.ascii_letters + string.digits + "!@#$%^&*"
        return ''.join(secrets.choice(characters) for _ in range(length))
    
    @staticmethod
    def check_password_strength(password):
        """Check password strength and return score (0-100)"""
        score = 0
        
        # Length check
        if len(password) >= 8:
            score += 20
        if len(password) >= 12:
            score += 10
        
        # Character variety
        if any(c.islower() for c in password):
            score += 10
        if any(c.isupper() for c in password):
            score += 10
        if any(c.isdigit() for c in password):
            score += 10
        if any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            score += 20
        
        # Common patterns penalty
        common_patterns = ['123', 'abc', 'password', 'qwerty', 'admin']
        if any(pattern in password.lower() for pattern in common_patterns):
            score -= 20
        
        return max(0, min(100, score))
    
    @staticmethod
    def create_jwt_tokens(user_id, role):
        """Create JWT access and refresh tokens"""
        access_token = create_access_token(
            identity=user_id,
            additional_claims={'role': role}
        )
        refresh_token = create_refresh_token(identity=user_id)
        
        return {
            'access_token': access_token,
            'refresh_token': refresh_token
        }
    
    @staticmethod
    def store_refresh_token(user_id, token):
        """Store refresh token in Redis"""
        redis_client.setex(f"refresh_token:{user_id}", 2592000, token)  # 30 days
    
    @staticmethod
    def revoke_refresh_token(user_id):
        """Revoke refresh token"""
        redis_client.delete(f"refresh_token:{user_id}")
    
    @staticmethod
    def is_token_revoked(user_id):
        """Check if refresh token is revoked"""
        return redis_client.get(f"refresh_token:{user_id}") is None

class SecurityUtils:
    @staticmethod
    def sanitize_input(text):
        """Sanitize user input to prevent XSS"""
        if not text:
            return ""
        
        # Remove potentially dangerous characters
        dangerous_chars = ['<', '>', '"', "'", '&', ';', '(', ')', 'script', 'javascript']
        sanitized = text
        
        for char in dangerous_chars:
            sanitized = sanitized.replace(char, '')
        
        return sanitized.strip()
    
    @staticmethod
    def validate_email(email):
        """Validate email format"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def log_security_event(event_type, user_id, ip_address, details=None):
        """Log security events"""
        event = {
            'type': event_type,
            'user_id': user_id,
            'ip_address': ip_address,
            'timestamp': datetime.utcnow(),
            'details': details or {}
        }
        
        # Store in Redis for real-time monitoring
        redis_client.lpush('security_events', str(event))
        redis_client.ltrim('security_events', 0, 999)  # Keep last 1000 events
