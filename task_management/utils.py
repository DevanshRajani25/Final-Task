from bson import ObjectId
from datetime import datetime

def obj_to_id(obj):
    return str(obj) if not isinstance(obj, ObjectId) else str(obj)

def doc_to_task(doc):
    return {
        "id": str(doc.get("_id")),
        "title": doc.get("title"),
        "description": doc.get("description"),
        "due_date": doc.get("due_date"),
        "priority": doc.get("priority"),
        "status": doc.get("status"),
        "created_by": doc.get("created_by"),
        "assigned_to": doc.get("assigned_to"),
        "comments": doc.get("comments", []),
        "history": doc.get("history", []),
        "created_at": doc.get("created_at"),
        "updated_at": doc.get("updated_at"),
    }

def doc_to_user(doc):
    return {
        "id": str(doc.get("_id")),
        "username": doc.get("username"),
        "email": doc.get("email"),
        "created_at": doc.get("created_at"),
    }
