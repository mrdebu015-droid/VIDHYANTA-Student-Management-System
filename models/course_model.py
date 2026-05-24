from extensions import mongo
from bson.objectid import ObjectId

def add_course(data):
    return mongo.db.courses.insert_one(data)

def get_all_courses():
    return list(mongo.db.courses.find())

def get_course_by_id(course_id):
    return mongo.db.courses.find_one({"_id": ObjectId(course_id)})

def update_course(course_id, data):
    return mongo.db.courses.update_one(
        {"_id": ObjectId(course_id)}, {"$set": data}
    )

def delete_course(course_id):
    return mongo.db.courses.delete_one({"_id": ObjectId(course_id)})
