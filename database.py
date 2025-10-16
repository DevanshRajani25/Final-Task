# Database connection and storing data of auth module

from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()

MONGO_URL = os.getenv("MONGO_URL")

if not MONGO_URL:
    raise ValueError("MONGO_URL not found in environment variables")

client = MongoClient(MONGO_URL)
db = client["AuthenticationDB"]

registered_users_collection = db["RegisteredUsers"]
logged_in_users_collection = db["LoggedInUsers"]
keys_collection = db["JWKKeys"]
