from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Module 1 - Auth
from auth_router import auth_router

# Module 2 - Task Management
from task_management.routes import user_router, task_router

# Module 3 - Event Management (if ready)
from event_management.routes import event_router

app = FastAPI(
    title="Unified Event & Task Management Platform",
    version="3.0.0",
    description="A platform integrating authentication, task management, and event booking."
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers - each only once
app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
app.include_router(user_router, prefix="/users", tags=["User Management"])
app.include_router(task_router, prefix="/tasks", tags=["Task Management"])
app.include_router(event_router, prefix="/events", tags=["Event Management"])  # Module 3

@app.get("/")
def root():
    return {"message": "Welcome to event Management Platform!"}
