from extensions import mongo

def add_grade(data):
    return mongo.db.grades.insert_one(data)

def get_grades_by_student(student_id):
    return list(mongo.db.grades.find({"student_id": student_id}))

def get_grades_by_course(course_id):
    return list(mongo.db.grades.find({"course_id": course_id}))
