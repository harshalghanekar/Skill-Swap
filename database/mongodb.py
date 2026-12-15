"""MongoDB connection and collection access. No Django ORM is used for app data."""
from functools import lru_cache
from pymongo import MongoClient, ASCENDING, DESCENDING
from django.conf import settings

@lru_cache(maxsize=1)
def client():
    return MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=4000, connectTimeoutMS=4000)

def db():
    return client()[settings.MONGODB_DATABASE]

def ensure_connection():
    client().admin.command("ping")

def prepare_collections():
    """Ensure project collections exist without dropping or modifying existing data."""
    d = db()
    existing = set(d.list_collection_names())
    for name in ("users", "skills", "exchanges", "exchange_requests", "learning_sessions", "reviews", "messages", "notifications", "membership_requests"):
        if name not in existing:
            d.create_collection(name)
    return d

def close_connection():
    """Close cached MongoDB sockets (for management scripts and tests)."""
    if client.cache_info().currsize:
        client().close()
        client.cache_clear()

def ensure_indexes():
    d = prepare_collections()
    d.users.create_index("username", unique=True)
    d.users.create_index("email_key", unique=True)
    d.membership_requests.create_index("username_key", unique=True, partialFilterExpression={"status":"Pending"}, name="pending_member_username_unique")
    d.membership_requests.create_index("email_key", unique=True, partialFilterExpression={"status":"Pending"}, name="pending_member_email_unique")
    d.membership_requests.create_index([("status", ASCENDING), ("created_at", DESCENDING)])
    d.skills.create_index([("owner", ASCENDING), ("kind", ASCENDING), ("name_key", ASCENDING)], unique=True)
    d.skills.create_index([("name_key", ASCENDING), ("category", ASCENDING), ("level", ASCENDING)])
    d.exchange_requests.create_index([("sender", ASCENDING), ("receiver", ASCENDING), ("requested_key", ASCENDING), ("offered_key", ASCENDING), ("status", ASCENDING)])
    d.learning_sessions.create_index([("participants", ASCENDING), ("starts_at", ASCENDING)])
    d.reviews.create_index([("exchange_id", ASCENDING), ("reviewer", ASCENDING)], unique=True)
    d.messages.create_index([("exchange_id", ASCENDING), ("created_at", ASCENDING)])
    d.notifications.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    return d
