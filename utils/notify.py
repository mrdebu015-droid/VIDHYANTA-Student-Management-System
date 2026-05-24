"""In-app notifications stored in MongoDB."""
from datetime import datetime


def push_notification(db, title, message, sender, recipient):
    """
    recipient: 'all_students' | username (teacher or student)
    """
    db.notifications.insert_one({
        'title': title,
        'message': message,
        'sender': sender,
        'recipient': recipient,
        'timestamp': datetime.now(),
    })
