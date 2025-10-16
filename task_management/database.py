from pymongo import MongoClient
from dotenv import load_dotenv
import os
from datetime import datetime

load_dotenv()

MONGO_URL = os.getenv("MONGO_URL")
if not MONGO_URL:
    raise ValueError("MONGO_URL not found in environment variables")

client = MongoClient(MONGO_URL)
db = client["TaskManagementDB"]

users_collection = db["Users"]
tasks_collection = db["Tasks"]
