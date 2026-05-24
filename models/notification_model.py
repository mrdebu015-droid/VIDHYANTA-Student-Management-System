from extensions import mongo

def add_notification(data):
    return mongo.db.notifications.insert_one(data)

def get_all_notifications():
    return list(mongo.db.notifications.find().sort("created_at", -1))
