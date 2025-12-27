from django.conf import settings
from pymongo import MongoClient

_client = None

def get_mongo():
    """Return a connected MongoDB database handle."""
    global _client
    if _client is None:
        _client = MongoClient(settings.MONGO_URI)
    return _client[settings.MONGO_DB_NAME]

def upsert(coll_name: str, data: dict, key=("id",)):
    """
    Upsert a document into `coll_name`.
    - key: tuple of field names to uniquely identify the doc (default: ("id",))
    - falls back to _id or a hash if no key fields are present
    """
    db = get_mongo()
    filt = {k: data.get(k) for k in key}
    filt = {k: v for k, v in filt.items() if v is not None}
    if not filt:
        if "_id" in data:
            filt = {"_id": data["_id"]}
        else:
            filt = {"_hash": hash(str(data))}
    db[coll_name].update_one(filt, {"$set": data}, upsert=True)

def insert(coll_name: str, data: dict):
    db = get_mongo()
    db[coll_name].insert_one(data)

def remove(coll_name: str, filt: dict):
    db = get_mongo()
    db[coll_name].delete_many(filt)
