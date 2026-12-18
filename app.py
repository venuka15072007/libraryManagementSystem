import os
import re
from datetime import datetime, timedelta
from functools import wraps

from bson import ObjectId
from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from pymongo import MongoClient, ReturnDocument
from werkzeug.security import check_password_hash, generate_password_hash


load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key")
app.config["MONGO_URI"] = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
app.config["DB_NAME"] = os.getenv("DB_NAME", "college_library")

mongo_client = MongoClient(
    app.config["MONGO_URI"],
    serverSelectionTimeoutMS=3000,
)


def get_db():
    return mongo_client[app.config["DB_NAME"]]


def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") != role or not session.get("user_id"):
                flash("Please log in to access this page.", "error")
                return redirect(url_for(f"{role}_login"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def valid_object_id(value):
    return ObjectId.is_valid(value)


def parse_quantity(value, field_name="Quantity"):
    try:
        quantity = int(value)
    except (TypeError, ValueError):
        flash(f"{field_name} must be a whole number.", "error")
        return None
    if quantity < 0:
        flash(f"{field_name} cannot be negative.", "error")
        return None
    return quantity


def book_search_filter(query):
    pattern = re.compile(re.escape(query.strip()), re.IGNORECASE)
    return {
        "$or": [
            {"book_name": pattern},
            {"author": pattern},
            {"category": pattern},
        ]
    }


def enrich_issue(issue, db):
    issue = dict(issue)
    issue["book"] = db.books.find_one({"book_id": issue["book_id"]})
    issue["student"] = db.students.find_one({"student_id": issue["student_id"]})
    return issue


@app.after_request
def prevent_cached_protected_pages(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.route("/")
def index():
    db = get_db()
    book_totals = list(
        db.books.find({}, {"quantity": 1, "available_quantity": 1})
    )
    stats = {
        "students": db.students.count_documents({}),
        "staff": db.staff.count_documents({}),
        "books": sum(book.get("quantity", 0) for book in book_totals),
        "available": sum(
            book.get("available_quantity", 0) for book in book_totals
        ),
        "issued": db.issued_books.count_documents({"status": "issued"}),
    }
    recently_added = list(
        db.books.find().sort("date_added", -1).limit(8)
    )
    return render_template(
        "index.html",
        stats=stats,
        recently_added=recently_added,
    )


@app.route("/search")
def search():
    query = request.args.get("q", "").strip()
    books = []
    if query:
        books = list(
            get_db().books.find(book_search_filter(query)).sort("date_added", -1)
        )
    return render_template("search.html", query=query, books=books)


@app.route("/api/books/search")
def api_book_search():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify([])
    books = list(
        get_db().books.find(book_search_filter(query)).sort("date_added", -1).limit(20)
    )
    for book in books:
        book["_id"] = str(book["_id"])
        book["date_added"] = book["date_added"].isoformat()
    return jsonify(books)


@app.route("/student/login", methods=["GET", "POST"])
def student_login():
    if session.get("role") == "student":
        return redirect(url_for("student_dashboard"))
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip()
        password = request.form.get("password", "")
        student = get_db().students.find_one({"student_id": student_id})
        if student and check_password_hash(student["password"], password):
            session.clear()
            session["role"] = "student"
            session["user_id"] = student["student_id"]
            session["name"] = student["student_name"]
            flash("Welcome back!", "success")
            return redirect(url_for("student_dashboard"))
        flash("Invalid Student ID or password.", "error")
    return render_template("login.html", role="student")


@app.route("/staff/login", methods=["GET", "POST"])
def staff_login():
    if session.get("role") == "staff":
        return redirect(url_for("staff_dashboard"))
    if request.method == "POST":
        staff_id = request.form.get("staff_id", "").strip()
        password = request.form.get("password", "")
        staff = get_db().staff.find_one({"staff_id": staff_id})
        if staff and check_password_hash(staff["password"], password):
            session.clear()
            session["role"] = "staff"
            session["user_id"] = staff["staff_id"]
            session["name"] = staff["staff_name"]
            flash("Welcome back!", "success")
            return redirect(url_for("staff_dashboard"))
        flash("Invalid Staff ID or password.", "error")
    return render_template("login.html", role="staff")


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        role = request.form.get("role")
        account_id = request.form.get("account_id", "").strip()
        if role in ("student", "staff") and account_id:
            collection = get_db().students if role == "student" else get_db().staff
            id_field = "student_id" if role == "student" else "staff_id"
            if collection.find_one({id_field: account_id}):
                flash(
                    "Your request was received. Please contact the librarian to reset your password.",
                    "success",
                )
                return redirect(url_for("forgot_password"))
        flash("Account not found. Check your ID and role.", "error")
    return render_template("forgot_password.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


@app.route("/student/dashboard")
@role_required("student")
def student_dashboard():
    db = get_db()
    student = db.students.find_one({"student_id": session["user_id"]})
    if not student:
        session.clear()
        flash("Your account is no longer available.", "error")
        return redirect(url_for("student_login"))

    issues = [
        enrich_issue(issue, db)
        for issue in db.issued_books.find(
            {"student_id": session["user_id"]}
        ).sort("issue_date", -1)
    ]
    active_issues = [issue for issue in issues if issue["status"] == "issued"]
    history = [issue for issue in issues if issue["status"] != "issued"]
    recently_added = list(db.books.find().sort("date_added", -1).limit(6))
    return render_template(
        "student_dashboard.html",
        student=student,
        active_issues=active_issues,
        history=history,
        recently_added=recently_added,
    )


@app.route("/staff/dashboard")
@role_required("staff")
def staff_dashboard():
    db = get_db()
    staff = db.staff.find_one({"staff_id": session["user_id"]})
    if not staff:
        session.clear()
        flash("Your staff account is no longer available.", "error")
        return redirect(url_for("staff_login"))

    books = list(db.books.find().sort("date_added", -1))
    students = list(db.students.find().sort("student_name", 1))
    issues = [
        enrich_issue(issue, db)
        for issue in db.issued_books.find().sort("issue_date", -1)
    ]
    now = datetime.utcnow()
    overdue = [
        issue
        for issue in issues
        if issue["status"] == "issued"
        and issue.get("due_date")
        and issue["due_date"] < now
    ]
    return render_template(
        "staff_dashboard.html",
        staff=staff,
        books=books,
        students=students,
        issues=issues,
        overdue=overdue,
    )


@app.route("/staff/books/add", methods=["POST"])
@role_required("staff")
def add_book():
    quantity = parse_quantity(request.form.get("quantity"))
    if quantity is None:
        return redirect(url_for("staff_dashboard"))
    db = get_db()
    book_id = request.form.get("book_id", "").strip()
    if not book_id or db.books.find_one({"book_id": book_id}):
        flash("Book ID is required and must be unique.", "error")
        return redirect(url_for("staff_dashboard"))

    db.books.insert_one(
        {
            "book_id": book_id,
            "book_name": request.form.get("book_name", "").strip(),
            "author": request.form.get("author", "").strip(),
            "category": request.form.get("category", "").strip(),
            "quantity": quantity,
            "available_quantity": quantity,
            "date_added": datetime.utcnow(),
            "cover_url": request.form.get("cover_url", "").strip(),
        }
    )
    flash("Book added successfully.", "success")
    return redirect(url_for("staff_dashboard"))


@app.route("/staff/books/<book_id>/update", methods=["POST"])
@role_required("staff")
def update_book(book_id):
    db = get_db()
    book = db.books.find_one({"book_id": book_id})
    if not book:
        abort(404)
    quantity = parse_quantity(request.form.get("quantity"))
    if quantity is None:
        return redirect(url_for("staff_dashboard"))
    issued_count = book["quantity"] - book["available_quantity"]
    if quantity < issued_count:
        flash(
            f"Quantity cannot be lower than {issued_count} currently issued copies.",
            "error",
        )
        return redirect(url_for("staff_dashboard"))

    db.books.update_one(
        {"book_id": book_id},
        {
            "$set": {
                "book_name": request.form.get("book_name", "").strip(),
                "author": request.form.get("author", "").strip(),
                "category": request.form.get("category", "").strip(),
                "quantity": quantity,
                "available_quantity": quantity - issued_count,
                "cover_url": request.form.get("cover_url", "").strip(),
            }
        },
    )
    flash("Book details updated.", "success")
    return redirect(url_for("staff_dashboard"))


@app.route("/staff/books/<book_id>/delete", methods=["POST"])
@role_required("staff")
def delete_book(book_id):
    db = get_db()
    if db.issued_books.find_one({"book_id": book_id, "status": "issued"}):
        flash("Cannot delete a book with active issued copies.", "error")
        return redirect(url_for("staff_dashboard"))
    result = db.books.delete_one({"book_id": book_id})
    if result.deleted_count:
        flash("Book deleted.", "success")
    else:
        flash("Book not found.", "error")
    return redirect(url_for("staff_dashboard"))


@app.route("/staff/students/add", methods=["POST"])
@role_required("staff")
def add_student():
    db = get_db()
    student_id = request.form.get("student_id", "").strip()
    password = request.form.get("password", "")
    if not student_id or not password:
        flash("Student ID and password are required.", "error")
        return redirect(url_for("staff_dashboard"))
    if db.students.find_one({"student_id": student_id}):
        flash("Student ID already exists.", "error")
        return redirect(url_for("staff_dashboard"))
    db.students.insert_one(
        {
            "student_id": student_id,
            "student_name": request.form.get("student_name", "").strip(),
            "department": request.form.get("department", "").strip(),
            "email": request.form.get("email", "").strip().lower(),
            "password": generate_password_hash(password),
        }
    )
    flash("Student account created.", "success")
    return redirect(url_for("staff_dashboard"))


@app.route("/staff/students/<student_id>/update", methods=["POST"])
@role_required("staff")
def update_student(student_id):
    db = get_db()
    student = db.students.find_one({"student_id": student_id})
    if not student:
        abort(404)
    update = {
        "student_name": request.form.get("student_name", "").strip(),
        "department": request.form.get("department", "").strip(),
        "email": request.form.get("email", "").strip().lower(),
    }
    password = request.form.get("password", "")
    if password:
        update["password"] = generate_password_hash(password)
    db.students.update_one({"student_id": student_id}, {"$set": update})
    flash("Student account updated.", "success")
    return redirect(url_for("staff_dashboard"))


@app.route("/staff/students/<student_id>/delete", methods=["POST"])
@role_required("staff")
def delete_student(student_id):
    db = get_db()
    if db.issued_books.find_one({"student_id": student_id, "status": "issued"}):
        flash("Cannot delete a student with active issued books.", "error")
        return redirect(url_for("staff_dashboard"))
    result = db.students.delete_one({"student_id": student_id})
    if result.deleted_count:
        flash("Student account deleted.", "success")
    else:
        flash("Student not found.", "error")
    return redirect(url_for("staff_dashboard"))


@app.route("/staff/issues/add", methods=["POST"])
@role_required("staff")
def issue_book():
    db = get_db()
    student_id = request.form.get("student_id", "").strip()
    book_id = request.form.get("book_id", "").strip()
    days = parse_quantity(request.form.get("days", "14"), "Issue duration")
    if days is None or days < 1:
        flash("Issue duration must be at least 1 day.", "error")
        return redirect(url_for("staff_dashboard"))
    if not db.students.find_one({"student_id": student_id}):
        flash("Student not found.", "error")
        return redirect(url_for("staff_dashboard"))

    book = db.books.find_one_and_update(
        {"book_id": book_id, "available_quantity": {"$gt": 0}},
        {"$inc": {"available_quantity": -1}},
        return_document=ReturnDocument.AFTER,
    )
    if not book:
        flash("Book is unavailable or does not exist.", "error")
        return redirect(url_for("staff_dashboard"))

    issue_date = datetime.utcnow()
    db.issued_books.insert_one(
        {
            "issue_id": f"ISS-{int(issue_date.timestamp() * 1000)}",
            "student_id": student_id,
            "book_id": book_id,
            "issue_date": issue_date,
            "due_date": issue_date + timedelta(days=days),
            "return_date": None,
            "status": "issued",
        }
    )
    flash("Book issued successfully.", "success")
    return redirect(url_for("staff_dashboard"))


@app.route("/staff/issues/<issue_id>/return", methods=["POST"])
@role_required("staff")
def return_book(issue_id):
    db = get_db()
    issue = db.issued_books.find_one({"issue_id": issue_id, "status": "issued"})
    if not issue:
        flash("Active issue record not found.", "error")
        return redirect(url_for("staff_dashboard"))
    db.issued_books.update_one(
        {"_id": issue["_id"]},
        {
            "$set": {
                "status": "returned",
                "return_date": datetime.utcnow(),
            }
        },
    )
    db.books.update_one(
        {"book_id": issue["book_id"]},
        {"$inc": {"available_quantity": 1}},
    )
    flash("Book return accepted.", "success")
    return redirect(url_for("staff_dashboard"))


@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404


@app.errorhandler(403)
def forbidden(_error):
    return render_template("404.html", message="Access denied."), 403


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
