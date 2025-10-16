from fastapi import APIRouter, HTTPException, Depends, status
from jose import jwt, JWTError
from datetime import datetime, timedelta
from dotenv import load_dotenv
from database import registered_users_collection, logged_in_users_collection, keys_collection
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
import os, uuid
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

load_dotenv()

ALGORITHM = "RS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_MINUTES = 120

auth_router = APIRouter(prefix="/auth", tags=["Authentication"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# KEY GENERATION & ROTATION #
def generate_jwk_pair():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    kid = str(uuid.uuid4())

    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()

    pub_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()

    keys_collection.insert_one({
        "kid": kid,
        "private_key": priv_pem,
        "public_key": pub_pem,
        "created_at": datetime.utcnow(),
        "active": True
    })
    return kid, priv_pem, pub_pem

def get_active_key():
    key = keys_collection.find_one({"active": True})
    if not key:
        kid, priv, pub = generate_jwk_pair()
        key = {"kid": kid, "private_key": priv, "public_key": pub}
    return key

def rotate_keys():
    old_key = keys_collection.find_one({"active": True})
    if old_key:
        keys_collection.update_one({"_id": old_key["_id"]}, {"$set": {"active": False}})
    generate_jwk_pair()

# PASSWORD HELPERS #
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_pwd: str, hashed_pwd: str) -> bool:
    return pwd_context.verify(plain_pwd, hashed_pwd)

# TOKEN HELPERS #
def create_token(data: dict, expires_delta: timedelta):
    key = get_active_key()
    to_encode = data.copy()
    expire = datetime.utcnow() + expires_delta
    to_encode.update({"exp": expire})
    token = jwt.encode(
        to_encode,
        key["private_key"],
        algorithm=ALGORITHM,
        headers={"kid": key["kid"]}  # ✅ Include KID in header
    )
    return token

def decode_token(token: str):
    try:
        unverified = jwt.get_unverified_header(token)
        kid = unverified.get("kid")
        key = keys_collection.find_one({"kid": kid})
        if not key:
            raise JWTError
        payload = jwt.decode(token, key["public_key"], algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

def get_current_user(token: str = Depends(oauth2_scheme)):
    payload = decode_token(token)
    username = payload.get("sub")
    if not username:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # ✅ Fix: match user without assuming 'is_deleted' exists
    user = registered_users_collection.find_one({"username": username})

    if not user or user.get("is_deleted", False):
        raise HTTPException(status_code=404, detail="User not found or deleted")

    return user
