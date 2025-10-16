from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class UserCreate(BaseModel):
    username: str
    email: Optional[str] = None

class UserOut(BaseModel):
    id: str
    username: str
    email: Optional[str] = None
    created_at: datetime

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    due_date: Optional[datetime] = None
    priority: Optional[str] = Field("Medium", pattern="^(Low|Medium|High)$")
    status: Optional[str] = Field("To Do", pattern="^(To Do|In Progress|Done|Blocked)$")

class TaskUpdate(BaseModel):
    title: Optional[str]
    description: Optional[str]
    due_date: Optional[datetime]
    priority: Optional[str] = Field(None, pattern="^(Low|Medium|High)$")
    status: Optional[str] = Field(None, pattern="^(To Do|In Progress|Done|Blocked)$")

class CommentCreate(BaseModel):
    comment: str

class AssignPayload(BaseModel):
    username: str

class TaskOut(BaseModel):
    id: str
    title: str
    description: Optional[str]
    due_date: Optional[datetime]
    priority: str
    status: str
    created_by: str
    assigned_to: Optional[str]
    comments: List[dict]
    history: List[dict]
    created_at: datetime
    updated_at: datetime
