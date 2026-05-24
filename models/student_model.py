from extensions import mongo
from bson.objectid import ObjectId

def add_student(data):
    return mongo.db.students.insert_one(data)

def get_all_students():
    return list(mongo.db.students.find())

def get_student_by_id(student_id):
    return mongo.db.students.find_one({"_id": ObjectId(student_id)})

def update_student(student_id, data):
    return mongo.db.students.update_one(
        {"_id": ObjectId(student_id)}, {"$set": data}
    )

def delete_student(student_id):
    return mongo.db.students.delete_one({"_id": ObjectId(student_id)})
