from extensions import mongo
from bson.objectid import ObjectId

def add_teacher(data):
    return mongo.db.teachers.insert_one(data)

def get_teacher_by_id(teacher_id):
    return mongo.db.teachers.find_one({"_id": ObjectId(teacher_id)})

def get_all_teachers():
    return list(mongo.db.teachers.find())

def update_teacher(teacher_id, data):
    return mongo.db.teachers.update_one(
        {"_id": ObjectId(teacher_id)}, {"$set": data}
    )
