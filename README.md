# CertGuard

> Certificate verification and issuance web app (Blue Carbon / university certificates).

## Overview

This is a Flask application for submitting, approving and verifying certificate-like records. It includes a simple simulated blockchain storage for approved certificates and user management via SQLite.

## Quick start

1. Create a Python 3.11+ environment and install dependencies (Flask, Flask-CORS):

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

2. Initialize database if needed (the app auto-creates tables on first run):

```bash
python create_database.py
python create_users_db.py
```

3. Run the app:

```bash
python app.py
```

4. Open http://127.0.0.1:5000 in your browser.

## Default credentials

- University: username: university, password: university123
- Student: username: student, password: student123
- Employer: username: employer, password: employer123
- Admin: username: admin, password: admin123

## Notes

- Uploaded certificate images and test DB files should not be committed. Use the `uploads/` folder locally; it is ignored by `.gitignore`.
- For production, run behind a WSGI server and secure the database and uploads.
