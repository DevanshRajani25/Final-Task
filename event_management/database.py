from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()
MONGO_URL = os.getenv("MONGO_URL")

client = MongoClient(MONGO_URL)
db = client["EventDB"]

events_collection = db["Events"]
bookings_collection = db["Bookings"]
