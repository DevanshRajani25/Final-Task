from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timedelta
from database import registered_users_collection, logged_in_users_collection
from auth_user_models import UserRegister, UserLogin, PasswordChange, PasswordReset
from auth_helper import hash_password, verify_password, create_token, decode_token, get_current_user, rotate_keys
from fastapi.security import OAuth2PasswordBearer

auth_router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

@auth_router.post("/register")
def create_account(user: UserRegister):
    """User creates new account"""
    if registered_users_collection.find_one({"username": user.username}):
        raise HTTPException(status_code=400, detail="User already exists")
    hashed_pwd = hash_password(user.password)
    registered_users_collection.insert_one({
        "username": user.username,
        "password": hashed_pwd,
        "is_deleted": False
    })
    return {"message": "User registered successfully!"}

@auth_router.post("/login")
def login_account(user: UserLogin):
    """Login user and return tokens"""
    db_user = registered_users_collection.find_one({"username": user.username})
    if not db_user or not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Invalid username or password!")
    access_token = create_token(
        {"sub": user.username, "type": "access"},
        timedelta(minutes=30)
    )
    refresh_token = create_token(
        {"sub": user.username, "type": "refresh"},
        timedelta(minutes=120)
    )
    logged_in_users_collection.update_one(
        {"username": user.username},
        {"$set": {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "logged_in": True,
            "last_login": datetime.now()
        }},
        upsert=True
    )
    return {
        "message": "Login successful!",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }

@auth_router.post("/refresh")
def refresh_token(refresh_token: str):
    """Generate new access token using refresh token"""
    payload = decode_token(refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    new_access = create_token(
        {"sub": payload["sub"], "type": "access"},
        timedelta(minutes=30)
    )
    return {"access_token": new_access}

@auth_router.put("/change_password")
def change_password(data: PasswordChange, current_user: dict = Depends(get_current_user)):
    """Users can change password after login"""
    if not verify_password(data.old_password, current_user["password"]):
        raise HTTPException(status_code=401, detail="Please enter correct old password!")
    new_hashed = hash_password(data.new_password)
    registered_users_collection.update_one(
        {"username": current_user["username"]},
        {"$set": {"password": new_hashed}}
    )
    return {"message": "Password changed successfully!"}

@auth_router.put("/reset_password/{username}")
def reset_password(username: str, data: PasswordReset):
    """Reset password without old password (e.g. forgot password)"""
    user = registered_users_collection.find_one({"username": username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found!")
    new_hashed = hash_password(data.new_password)
    registered_users_collection.update_one(
        {"username": username},
        {"$set": {"password": new_hashed}}
    )
    return {"message": "Password reset successfully!"}

@auth_router.delete("/soft_delete")
def soft_delete(current_user: dict = Depends(get_current_user)):
    """Soft delete user account"""
    registered_users_collection.update_one(
        {"username": current_user["username"]},
        {"$set": {"is_deleted": True}}
    )
    return {"message": "Account Soft deleted successfully!"}

@auth_router.delete("/logout")
def logout(current_user: dict = Depends(get_current_user)):
    """Logout user and clear tokens."""
    logged_in_users_collection.delete_one({"username": current_user["username"]})
    return {"message": "Logout successful!"}

@auth_router.post("/rotate_keys")
def manual_key_rotation():
    """Manual trigger for JWK rotation"""
    rotate_keys()
    return {"message": "Keys rotated successfully!"}
