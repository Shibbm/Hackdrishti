"""MongoDB connection (pymongo) + JSON helpers."""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING, MongoClient

from config import settings

_client = None
_db = None


def get_db():
    global _client, _db
    if _db is None:
        if settings.mongo_uri.startswith("mongomock://"):  # local tests only
            import mongomock
            _client = mongomock.MongoClient(tz_aware=True)
        else:
            _client = MongoClient(settings.mongo_uri, tz_aware=True, serverSelectionTimeoutMS=10000)
            _client.admin.command("ping")
        _db = _client[settings.mongo_db]
        print(f"[db] connected to MongoDB database '{settings.mongo_db}'")
    return _db


def ensure_indexes() -> None:
    db = get_db()
    db.hackathons.create_index([("source", ASCENDING), ("externalId", ASCENDING)], unique=True)
    db.hackathons.create_index([("deadline", ASCENDING)])
    db.selections.create_index([("status", ASCENDING), ("createdAt", DESCENDING)])
    db.registrations.create_index([("rollNo", ASCENDING), ("hackathon.externalId", ASCENDING)], unique=True)
    db.fetch_runs.create_index([("finishedAt", DESCENDING)])
    db.mail_logs.create_index([("createdAt", DESCENDING)])


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def oid(value: str) -> ObjectId | None:
    return ObjectId(value) if ObjectId.is_valid(value) else None


def serialize(obj):
    """ObjectId -> str, datetime -> ISO-8601 (UTC), recursively."""
    if isinstance(obj, list):
        return [serialize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: serialize(v) for k, v in obj.items()}
    if isinstance(obj, ObjectId):
        return str(obj)
    if isinstance(obj, datetime):
        if obj.tzinfo is None:
            obj = obj.replace(tzinfo=timezone.utc)
        return obj.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    return obj
