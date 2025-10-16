from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from datetime import datetime
from task_management.database import users_collection, tasks_collection
from task_management.models import (
    UserCreate, UserOut, TaskCreate, TaskUpdate,
    TaskOut, CommentCreate, AssignPayload
)
from task_management.utils import doc_to_task, doc_to_user
from auth_helper import get_current_user

user_router = APIRouter(prefix="/users", tags=["Users"])
task_router = APIRouter(prefix="/tasks", tags=["Tasks"])

# User Management APIs

@user_router.post("", response_model=UserOut)
def create_user(payload: UserCreate, current_user: dict = Depends(get_current_user)):
    exists = users_collection.find_one({"username": payload.username})
    if exists:
        raise HTTPException(status_code=400, detail="User already exists")
    doc = {
        "username": payload.username,
        "email": payload.email,
        "created_at": datetime.utcnow()
    }
    res = users_collection.insert_one(doc)
    created = users_collection.find_one({"_id": res.inserted_id})
    return doc_to_user(created)

@user_router.get("", response_model=List[UserOut])
def get_all_users(current_user: dict = Depends(get_current_user)):
    docs = list(users_collection.find({}))
    return [doc_to_user(d) for d in docs]

@user_router.get("/{user_id}", response_model=UserOut)
def get_user_by_id(user_id: str, current_user: dict = Depends(get_current_user)):
    from bson import ObjectId
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user id")
    doc = users_collection.find_one({"_id": ObjectId(user_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="User not found")
    return doc_to_user(doc)

@user_router.delete("/{user_id}")
def delete_user(user_id: str, current_user: dict = Depends(get_current_user)):
    from bson import ObjectId
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user id")
    res = users_collection.delete_one({"_id": ObjectId(user_id)})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    # Optionally unassign tasks assigned to this user
    tasks_collection.update_many({"assigned_to": {"$eq": current_user["username"]}}, {"$set": {"assigned_to": None}})
    return {"message": "User deleted successfully"}

# Task Management APIs

@task_router.post("", response_model=TaskOut)
def create_task(payload: TaskCreate, current_user: dict = Depends(get_current_user)):
    now = datetime.utcnow()
    doc = {
        "title": payload.title,
        "description": payload.description,
        "due_date": payload.due_date,
        "priority": payload.priority,
        "status": payload.status,
        "created_by": current_user["username"],
        "assigned_to": None,
        "comments": [],
        "history": [],
        "created_at": now,
        "updated_at": now
    }
    res = tasks_collection.insert_one(doc)
    created = tasks_collection.find_one({"_id": res.inserted_id})
    return doc_to_task(created)

@task_router.put("/{task_id}", response_model=TaskOut)
def update_task(task_id: str, payload: TaskUpdate, current_user: dict = Depends(get_current_user)):
    from bson import ObjectId
    if not ObjectId.is_valid(task_id):
        raise HTTPException(status_code=400, detail="Invalid task id")
    old = tasks_collection.find_one({"_id": ObjectId(task_id)})
    if not old:
        raise HTTPException(status_code=404, detail="Task not found")
    updates = {}
    history_entries = []
    fields = ["title", "description", "due_date", "priority", "status"]
    for f in fields:
        new_val = getattr(payload, f)
        if new_val is not None:
            old_val = old.get(f)
            if old_val != new_val:
                updates[f] = new_val
                history_entries.append({
                    "field_changed": f,
                    "old_value": old_val,
                    "new_value": new_val,
                    "timestamp": datetime.utcnow(),
                    "user": current_user["username"]
                })
    if not updates:
        updated = tasks_collection.find_one({"_id": ObjectId(task_id)})
        return doc_to_task(updated)
    updates["updated_at"] = datetime.utcnow()
    if history_entries:
        tasks_collection.update_one({"_id": ObjectId(task_id)}, {"$push": {"history": {"$each": history_entries}}})
    tasks_collection.update_one({"_id": ObjectId(task_id)}, {"$set": updates})
    updated = tasks_collection.find_one({"_id": ObjectId(task_id)})
    return doc_to_task(updated)

@task_router.delete("/{task_id}")
def delete_task(task_id: str, current_user: dict = Depends(get_current_user)):
    from bson import ObjectId
    if not ObjectId.is_valid(task_id):
        raise HTTPException(status_code=400, detail="Invalid task id")
    res = tasks_collection.delete_one({"_id": ObjectId(task_id)})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": "Task deleted successfully"}

@task_router.get("", response_model=List[TaskOut])
def get_tasks(
    status: Optional[str] = Query(None, regex="^(To Do|In Progress|Done|Blocked)$"),
    priority: Optional[str] = Query(None, regex="^(Low|Medium|High)$"),
    due_date: Optional[datetime] = None,
    current_user: dict = Depends(get_current_user)
):
    q = {}
    if status:
        q["status"] = status
    if priority:
        q["priority"] = priority
    if due_date:
        q["due_date"] = {"$lte": due_date}
    docs = list(tasks_collection.find(q))
    return [doc_to_task(d) for d in docs]

# Assignment & Tracking

@task_router.post("/{task_id}/assign")
def assign_task(task_id: str, payload: AssignPayload, current_user: dict = Depends(get_current_user)):
    from bson import ObjectId
    if not ObjectId.is_valid(task_id):
        raise HTTPException(status_code=400, detail="Invalid task id")
    task = tasks_collection.find_one({"_id": ObjectId(task_id)})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    user = users_collection.find_one({"username": payload.username})
    if not user:
        raise HTTPException(status_code=404, detail="Assignee not found")
    old_assignee = task.get("assigned_to")
    if old_assignee != payload.username:
        history_entry = {
            "field_changed": "assigned_to",
            "old_value": old_assignee,
            "new_value": payload.username,
            "timestamp": datetime.utcnow(),
            "user": current_user["username"]
        }
        tasks_collection.update_one({"_id": ObjectId(task_id)}, {"$set": {"assigned_to": payload.username, "updated_at": datetime.utcnow()}, "$push": {"history": history_entry}})
    return {"message": "Task assigned successfully"}

@task_router.get("/user/{username}", response_model=List[TaskOut])
def get_tasks_for_user(username: str, current_user: dict = Depends(get_current_user)):
    docs = list(tasks_collection.find({"assigned_to": username}))
    return [doc_to_task(d) for d in docs]

# Comments

@task_router.post("/{task_id}/comment")
def add_comment(task_id: str, payload: CommentCreate, current_user: dict = Depends(get_current_user)):
    from bson import ObjectId
    if not ObjectId.is_valid(task_id):
        raise HTTPException(status_code=400, detail="Invalid task id")
    task = tasks_collection.find_one({"_id": ObjectId(task_id)})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    comment = {
        "user": current_user["username"],
        "comment": payload.comment,
        "timestamp": datetime.utcnow()
    }
    tasks_collection.update_one({"_id": ObjectId(task_id)}, {"$push": {"comments": comment}, "$set": {"updated_at": datetime.utcnow()}})
    return {"message": "Comment added successfully"}

@task_router.get("/{task_id}/comments")
def get_comments(task_id: str, current_user: dict = Depends(get_current_user)):
    from bson import ObjectId
    if not ObjectId.is_valid(task_id):
        raise HTTPException(status_code=400, detail="Invalid task id")
    task = tasks_collection.find_one({"_id": ObjectId(task_id)}, {"comments": 1})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task.get("comments", [])

@task_router.get("/{task_id}/history")
def get_history(task_id: str, current_user: dict = Depends(get_current_user)):
    from bson import ObjectId
    if not ObjectId.is_valid(task_id):
        raise HTTPException(status_code=400, detail="Invalid task id")
    task = tasks_collection.find_one({"_id": ObjectId(task_id)}, {"history": 1})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task.get("history", [])
