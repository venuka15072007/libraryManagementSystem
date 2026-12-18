# College Library Management System

A complete Flask and MongoDB web application for managing a college library. It includes separate student and staff portals, role-based access, catalog search, circulation, statistics, and account management.

## Project Structure

```text
library-management-system/
├── app.py
├── seed.py
├── requirements.txt
├── .env.example
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── forgot_password.html
│   ├── search.html
│   ├── student_dashboard.html
│   ├── staff_dashboard.html
│   └── 404.html
└── static/
    ├── css/style.css
    ├── js/app.js
    └── images/book-placeholder.svg
```

## Requirements

- Windows 10/11 or another supported operating system
- Python 3.10 or newer
- MongoDB Community Server running locally, or a MongoDB Atlas connection string
- VS Code (recommended)

## Run in VS Code

1. Open the project folder in VS Code.
2. Open a terminal in the project folder.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, run:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   ```

4. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

5. Start MongoDB. For a local installation, start the MongoDB service or run `mongod`.
6. Copy `.env.example` to `.env` and change `SECRET_KEY`:

   ```powershell
   Copy-Item .env.example .env
   ```

7. Seed the database with sample accounts and books:

   ```powershell
   python seed.py
   ```

8. Start Flask:

   ```powershell
   python app.py
   ```

9. Open `http://127.0.0.1:5000` in a browser.

## Sample Accounts

| Role | ID | Password |
|---|---|---|
| Student | STU001 | student123 |
| Staff | STAFF001 | staff123 |

Change the sample passwords after initial use. The application stores passwords using Werkzeug password hashes.

## MongoDB Configuration

The default connection is `mongodb://localhost:27017/`, and the default database is `college_library`. Configure them in `.env`:

```env
MONGO_URI=mongodb://localhost:27017/
DB_NAME=college_library
SECRET_KEY=your-long-random-secret
FLASK_DEBUG=false
```

For MongoDB Atlas, set `MONGO_URI` to your Atlas connection string. The database and collections are created automatically when the application or seed script writes data.

## Collections

- `students`: student_id, student_name, department, email, password
- `staff`: staff_id, staff_name, email, password
- `books`: book_id, book_name, author, category, quantity, available_quantity, date_added, cover_url
- `issued_books`: issue_id, student_id, book_id, issue_date, due_date, return_date, status

## Security and Session Behavior

- Student and staff authentication uses separate collections and routes.
- Flask sessions store only the authenticated role and account ID.
- Protected dashboards require the matching role.
- Logout clears the session and responses prevent browser caching.
- Passwords are hashed and never stored in plain text.
- Staff-only routes enforce staff role authorization.

## Production Note

For production, use a production WSGI server, a strong `SECRET_KEY`, HTTPS, MongoDB authentication/TLS, and a secure environment configuration. The included Flask development server is intended for local development.
