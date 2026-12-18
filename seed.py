import os
from datetime import datetime

from dotenv import load_dotenv
from pymongo import MongoClient
from werkzeug.security import generate_password_hash


load_dotenv()

client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017/"))
db = client[os.getenv("DB_NAME", "college_library")]


def upsert(collection, key, document):
    collection.update_one({key: document[key]}, {"$set": document}, upsert=True)


db.students.create_index("student_id", unique=True)
db.staff.create_index("staff_id", unique=True)
db.books.create_index("book_id", unique=True)
db.issued_books.create_index("issue_id", unique=True)

upsert(
    db.staff,
    "staff_id",
    {
        "staff_id": "STAFF001",
        "staff_name": "Library Administrator",
        "email": "admin@college.edu",
        "password": generate_password_hash("staff123"),
    },
)

upsert(
    db.students,
    "student_id",
    {
        "student_id": "STU001",
        "student_name": "Aarav Sharma",
        "department": "Computer Science",
        "email": "aarav@college.edu",
        "password": generate_password_hash("student123"),
    },
)

sample_books = [
    {
        "book_id": "BOOK001",
        "book_name": "Introduction to Algorithms",
        "author": "Thomas H. Cormen",
        "category": "Computer Science",
        "quantity": 4,
        "available_quantity": 4,
        "date_added": datetime.utcnow(),
        "cover_url": "",
    },
    {
        "book_id": "BOOK002",
        "book_name": "Clean Code",
        "author": "Robert C. Martin",
        "category": "Programming",
        "quantity": 3,
        "available_quantity": 3,
        "date_added": datetime.utcnow(),
        "cover_url": "",
    },
    {
        "book_id": "BOOK003",
        "book_name": "The Pragmatic Programmer",
        "author": "David Thomas & Andrew Hunt",
        "category": "Programming",
        "quantity": 2,
        "available_quantity": 2,
        "date_added": datetime.utcnow(),
        "cover_url": "",
    },
]

for book in sample_books:
    upsert(db.books, "book_id", book)

print("MongoDB sample data seeded successfully.")
print("Student login: STU001 / student123")
print("Staff login: STAFF001 / staff123")
