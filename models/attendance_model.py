from extensions import mongo

def mark_attendance(student_id, course_id, attended_classes, total_classes):
    return mongo.db.attendance.update_one(
        {"student_id": student_id, "course_id": course_id},
        {"$set": {"attended_classes": attended_classes, "total_classes": total_classes}},
        upsert=True
    )

def get_attendance(student_id, course_id):
    return mongo.db.attendance.find_one({"student_id": student_id, "course_id": course_id})
