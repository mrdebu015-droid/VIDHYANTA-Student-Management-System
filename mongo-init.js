// MongoDB initialization script for Student Management System
db = db.getSiblingDB('student_management_advanced');

// Create collections with validation
db.createCollection('users', {
  validator: {
    $jsonSchema: {
      bsonType: 'object',
      required: ['username', 'email', 'password_hash', 'role'],
      properties: {
        username: {
          bsonType: 'string',
          minLength: 3,
          maxLength: 50
        },
        email: {
          bsonType: 'string',
          pattern: '^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        },
        password_hash: {
          bsonType: 'string'
        },
        role: {
          bsonType: 'string',
          enum: ['student', 'teacher', 'admin']
        }
      }
    }
  }
});

db.createCollection('courses');
db.createCollection('assignments');
db.createCollection('grades');
db.createCollection('attendance');
db.createCollection('notifications');
db.createCollection('messages');

// Create indexes for better performance
db.users.createIndex({ 'username': 1 }, { unique: true });
db.users.createIndex({ 'email': 1 }, { unique: true });
db.courses.createIndex({ 'code': 1 }, { unique: true });
db.assignments.createIndex({ 'course': 1, 'due_date': 1 });
db.grades.createIndex({ 'student': 1, 'assignment': 1 });
db.attendance.createIndex({ 'student': 1, 'date': 1 });
db.notifications.createIndex({ 'user_id': 1, 'timestamp': -1 });

print('Database initialized successfully!');
