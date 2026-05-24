from extensions import mongo
from bson.objectid import ObjectId

def add_assignment(data):
    return mongo.db.assignments.insert_one(data)

def get_assignments_by_course(course_id):
    return list(mongo.db.assignments.find({"course_id": course_id}))

def get_assignment_by_id(assignment_id):
    return mongo.db.assignments.find_one({"_id": ObjectId(assignment_id)})

def update_assignment(assignment_id, data):
    return mongo.db.assignments.update_one(
        {"_id": ObjectId(assignment_id)}, {"$set": data}
    )

def delete_assignment(assignment_id):
    return mongo.db.assignments.delete_one({"_id": ObjectId(assignment_id)})
