import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import re
import requests
import json
from typing import List, Dict, Any, Tuple
import io
import base64

class AIAnalytics:
    def __init__(self, mongo_db):
        self.db = mongo_db
    
    def predict_student_performance(self, student_id: str) -> Dict[str, Any]:
        """Predict student performance using machine learning"""
        # Get student data
        student_grades = list(self.db.grades.find({'student': student_id}))
        student_attendance = list(self.db.attendance.find({'student': student_id}))
        student_assignments = list(self.db.assignments.find())
        
        if not student_grades:
            return {'prediction': 'Insufficient data', 'confidence': 0}
        
        # Prepare features
        features = self._extract_features(student_grades, student_attendance, student_assignments)
        
        # Simple prediction model (in production, use trained ML model)
        avg_grade = np.mean([g['grade'] for g in student_grades])
        attendance_rate = self._calculate_attendance_rate(student_attendance)
        
        # Predict based on trends
        if avg_grade >= 85 and attendance_rate >= 0.9:
            prediction = 'Excellent'
            confidence = 0.9
        elif avg_grade >= 75 and attendance_rate >= 0.8:
            prediction = 'Good'
            confidence = 0.8
        elif avg_grade >= 65 and attendance_rate >= 0.7:
            prediction = 'Average'
            confidence = 0.7
        else:
            prediction = 'Needs Improvement'
            confidence = 0.8
        
        return {
            'prediction': prediction,
            'confidence': confidence,
            'avg_grade': avg_grade,
            'attendance_rate': attendance_rate,
            'recommendations': self._generate_recommendations(avg_grade, attendance_rate)
        }
    
    def detect_plagiarism(self, text: str) -> Dict[str, Any]:
        """Simple plagiarism detection using text similarity"""
        # This is a simplified version - in production, use services like Turnitin API
        
        # Check for common plagiarism patterns
        suspicious_patterns = [
            r'\b(according to|it is said that|studies show)\b',
            r'\b(however|moreover|furthermore)\b.*\b(however|moreover|furthermore)\b',
            r'\b(the fact that|it is important to note)\b'
        ]
        
        plagiarism_score = 0
        detected_patterns = []
        
        for pattern in suspicious_patterns:
            matches = re.findall(pattern, text.lower())
            if matches:
                plagiarism_score += len(matches) * 10
                detected_patterns.extend(matches)
        
        # Check for repeated phrases
        words = text.lower().split()
        word_freq = {}
        for word in words:
            if len(word) > 3:  # Only check longer words
                word_freq[word] = word_freq.get(word, 0) + 1
        
        repeated_words = {word: freq for word, freq in word_freq.items() if freq > 3}
        if repeated_words:
            plagiarism_score += len(repeated_words) * 5
        
        plagiarism_score = min(plagiarism_score, 100)
        
        return {
            'plagiarism_score': plagiarism_score,
            'risk_level': 'High' if plagiarism_score > 70 else 'Medium' if plagiarism_score > 40 else 'Low',
            'detected_patterns': detected_patterns,
            'repeated_words': repeated_words
        }
    
    def auto_grade_assignment(self, assignment_text: str, rubric: Dict[str, Any]) -> Dict[str, Any]:
        """Auto-grade assignment using AI (simplified version)"""
        # This is a simplified version - in production, use OpenAI API or similar
        
        # Basic scoring based on text analysis
        word_count = len(assignment_text.split())
        sentence_count = len(re.findall(r'[.!?]+', assignment_text))
        
        # Check for key elements
        has_introduction = any(word in assignment_text.lower() for word in ['introduction', 'intro', 'beginning'])
        has_conclusion = any(word in assignment_text.lower() for word in ['conclusion', 'summary', 'ending'])
        has_citations = bool(re.search(r'\([^)]*\d{4}[^)]*\)', assignment_text))
        
        # Calculate score
        score = 0
        max_score = rubric.get('max_score', 100)
        
        # Word count (20% of grade)
        if word_count >= rubric.get('min_words', 500):
            score += max_score * 0.2
        elif word_count >= rubric.get('min_words', 500) * 0.8:
            score += max_score * 0.15
        
        # Structure (30% of grade)
        if has_introduction:
            score += max_score * 0.1
        if has_conclusion:
            score += max_score * 0.1
        if has_citations:
            score += max_score * 0.1
        
        # Content quality (50% of grade) - simplified
        avg_sentence_length = word_count / sentence_count if sentence_count > 0 else 0
        if 10 <= avg_sentence_length <= 25:
            score += max_score * 0.2
        elif 8 <= avg_sentence_length <= 30:
            score += max_score * 0.15
        
        # Check for academic vocabulary
        academic_words = ['analysis', 'evaluate', 'compare', 'contrast', 'demonstrate', 'illustrate']
        academic_count = sum(1 for word in academic_words if word in assignment_text.lower())
        score += min(academic_count * max_score * 0.05, max_score * 0.3)
        
        score = min(score, max_score)
        
        return {
            'score': round(score, 2),
            'max_score': max_score,
            'feedback': self._generate_feedback(score, max_score, {
                'word_count': word_count,
                'has_introduction': has_introduction,
                'has_conclusion': has_conclusion,
                'has_citations': has_citations,
                'academic_vocabulary': academic_count
            })
        }
    
    def generate_smart_recommendations(self, student_id: str) -> List[Dict[str, Any]]:
        """Generate personalized recommendations for students"""
        recommendations = []
        
        # Get student data
        student_grades = list(self.db.grades.find({'student': student_id}))
        student_attendance = list(self.db.attendance.find({'student': student_id}))
        student_assignments = list(self.db.assignments.find())
        
        if not student_grades:
            return [{'type': 'general', 'message': 'Complete your first assignment to get personalized recommendations!'}]
        
        avg_grade = np.mean([g['grade'] for g in student_grades])
        attendance_rate = self._calculate_attendance_rate(student_attendance)
        
        # Grade-based recommendations
        if avg_grade < 70:
            recommendations.append({
                'type': 'academic',
                'priority': 'high',
                'message': 'Your grades suggest you need additional support. Consider attending office hours.',
                'action': 'Schedule a meeting with your instructor'
            })
        elif avg_grade < 80:
            recommendations.append({
                'type': 'academic',
                'priority': 'medium',
                'message': 'You\'re doing well! Focus on improving weak areas to reach the next level.',
                'action': 'Review past assignments for improvement opportunities'
            })
        
        # Attendance recommendations
        if attendance_rate < 0.8:
            recommendations.append({
                'type': 'attendance',
                'priority': 'high',
                'message': 'Your attendance is below 80%. Regular attendance is crucial for success.',
                'action': 'Set up attendance reminders'
            })
        
        # Study habit recommendations
        recent_grades = sorted(student_grades, key=lambda x: x.get('graded_on', datetime.min), reverse=True)[:5]
        if len(recent_grades) >= 3:
            recent_avg = np.mean([g['grade'] for g in recent_grades])
            if recent_avg < avg_grade - 10:
                recommendations.append({
                    'type': 'study_habits',
                    'priority': 'medium',
                    'message': 'Your recent performance has declined. Consider adjusting your study schedule.',
                    'action': 'Create a new study plan'
                })
        
        return recommendations
    
    def cluster_students(self) -> Dict[str, Any]:
        """Cluster students based on performance patterns"""
        students = list(self.db.users.find({'role': 'student'}))
        
        if len(students) < 3:
            return {'clusters': [], 'message': 'Need at least 3 students for clustering'}
        
        # Prepare data for clustering
        student_data = []
        student_ids = []
        
        for student in students:
            grades = list(self.db.grades.find({'student': student['username']}))
            attendance = list(self.db.attendance.find({'student': student['username']}))
            
            if grades:
                avg_grade = np.mean([g['grade'] for g in grades])
                attendance_rate = self._calculate_attendance_rate(attendance)
                assignment_count = len(grades)
                
                student_data.append([avg_grade, attendance_rate, assignment_count])
                student_ids.append(student['username'])
        
        if len(student_data) < 3:
            return {'clusters': [], 'message': 'Insufficient data for clustering'}
        
        # Perform clustering
        scaler = StandardScaler()
        scaled_data = scaler.fit_transform(student_data)
        
        kmeans = KMeans(n_clusters=min(3, len(student_data)), random_state=42)
        clusters = kmeans.fit_predict(scaled_data)
        
        # Organize results
        cluster_results = {}
        for i, student_id in enumerate(student_ids):
            cluster_id = int(clusters[i])
            if cluster_id not in cluster_results:
                cluster_results[cluster_id] = {
                    'students': [],
                    'avg_grade': 0,
                    'avg_attendance': 0,
                    'characteristics': []
                }
            
            cluster_results[cluster_id]['students'].append(student_id)
            cluster_results[cluster_id]['avg_grade'] += student_data[i][0]
            cluster_results[cluster_id]['avg_attendance'] += student_data[i][1]
        
        # Calculate averages and characteristics
        for cluster_id, data in cluster_results.items():
            student_count = len(data['students'])
            data['avg_grade'] /= student_count
            data['avg_attendance'] /= student_count
            
            # Define characteristics
            if data['avg_grade'] >= 85 and data['avg_attendance'] >= 0.9:
                data['characteristics'] = ['High Performers', 'Excellent Attendance']
            elif data['avg_grade'] >= 75:
                data['characteristics'] = ['Good Performers', 'Above Average']
            else:
                data['characteristics'] = ['Need Support', 'Requires Attention']
        
        return {'clusters': cluster_results}
    
    def _extract_features(self, grades, attendance, assignments):
        """Extract features for ML model"""
        if not grades:
            return []
        
        avg_grade = np.mean([g['grade'] for g in grades])
        grade_std = np.std([g['grade'] for g in grades])
        attendance_rate = self._calculate_attendance_rate(attendance)
        
        return [avg_grade, grade_std, attendance_rate]
    
    def _calculate_attendance_rate(self, attendance_records):
        """Calculate attendance rate"""
        if not attendance_records:
            return 0
        
        present_count = len([a for a in attendance_records if a.get('status') == 'Present'])
        return present_count / len(attendance_records)
    
    def _generate_recommendations(self, avg_grade, attendance_rate):
        """Generate recommendations based on performance"""
        recommendations = []
        
        if avg_grade < 70:
            recommendations.append("Consider seeking additional academic support")
        if attendance_rate < 0.8:
            recommendations.append("Improve attendance to boost performance")
        if avg_grade >= 85:
            recommendations.append("Excellent work! Consider taking on additional challenges")
        
        return recommendations
    
    def _generate_feedback(self, score, max_score, metrics):
        """Generate detailed feedback for auto-grading"""
        feedback = []
        
        if score >= max_score * 0.9:
            feedback.append("Excellent work! Your assignment demonstrates strong understanding.")
        elif score >= max_score * 0.8:
            feedback.append("Good work! Minor improvements could enhance your grade.")
        elif score >= max_score * 0.7:
            feedback.append("Satisfactory work. Consider addressing the areas mentioned below.")
        else:
            feedback.append("This assignment needs significant improvement.")
        
        # Specific feedback
        if metrics['word_count'] < 500:
            feedback.append(f"Consider expanding your content (currently {metrics['word_count']} words).")
        
        if not metrics['has_introduction']:
            feedback.append("Add a clear introduction to your assignment.")
        
        if not metrics['has_conclusion']:
            feedback.append("Include a conclusion to summarize your main points.")
        
        if not metrics['has_citations']:
            feedback.append("Consider adding citations to support your arguments.")
        
        return feedback

class SmartNotifications:
    def __init__(self, mongo_db, socketio):
        self.db = mongo_db
        self.socketio = socketio
    
    def send_intelligent_notification(self, user_id: str, notification_type: str, data: Dict[str, Any]):
        """Send intelligent notifications based on user behavior"""
        # Get user preferences
        user_prefs = self.db.user_preferences.find_one({'user_id': user_id}) or {}
        
        # Determine notification method based on preferences and urgency
        if notification_type == 'urgent':
            self._send_immediate_notification(user_id, data)
        elif user_prefs.get('email_notifications', True):
            self._send_email_notification(user_id, data)
        
        # Store notification
        self.db.notifications.insert_one({
            'user_id': user_id,
            'type': notification_type,
            'data': data,
            'timestamp': datetime.utcnow(),
            'read': False
        })
        
        # Send real-time notification
        self.socketio.emit('new_notification', data, room=user_id)
    
    def _send_immediate_notification(self, user_id: str, data: Dict[str, Any]):
        """Send immediate notification via WebSocket"""
        self.socketio.emit('urgent_notification', data, room=user_id)
    
    def _send_email_notification(self, user_id: str, data: Dict[str, Any]):
        """Send email notification"""
        # Implementation would use Flask-Mail
        pass
