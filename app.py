import os
import json
from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
import sqlite3
import hashlib # Import the hashlib library
from datetime import datetime

# Make sure you have your other files like create_database.py
from create_database import create_table
from create_users_db import create_users_table

DB_FILE = "blue_carbon.db"
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes
UPLOAD_FOLDER = 'uploads'
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Ensure tables exist
create_table()
create_users_table()

# A simple route to confirm the server is working
@app.route('/')
def home():
    return render_template('welcome.html')

# Add this to app.py so Python knows about the blockchain page
@app.route('/blockchain')
def blockchain():
    return render_template('blockchain.html')

@app.route('/university')
def university_dashboard():
    """University dashboard page"""
    return render_template('university.html')

@app.route('/login', methods=['POST'])
def login():
    """Handle user login"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    role = data.get('role')
    
    if not username or not password or not role:
        return jsonify({"success": False, "message": "Missing credentials"}), 400
    
    # Hash the password
    hashed_password = hashlib.sha256(password.encode()).hexdigest()
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Check if user exists with correct credentials and role
        cursor.execute("""
            SELECT id, username, role FROM users 
            WHERE username = ? AND password = ? AND role = ?
        """, (username, hashed_password, role))
        
        user = cursor.fetchone()
        
        if user:
            return jsonify({
                "success": True,
                "message": "Login successful",
                "user": {
                    "id": user[0],
                    "username": user[1],
                    "role": user[2]
                }
            }), 200
        else:
            return jsonify({"success": False, "message": "Invalid credentials"}), 401
    
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    
    finally:
        if conn:
            conn.close()

@app.route('/submit', methods=['POST'])
def submit_data():
    data = request.form
    file = request.files['image']
    username = data["username"]
    trees = data["trees"]
    location = data["location"]
    date = data["date"]
    
    if not file:
        return jsonify ({ "error" : " no image file provided"}), 400
    
    if file.filename =='':
        return jsonify({"error ": "no image name"}), 400
    
    if not username or not trees or not location or not date:
        return jsonify({"error": "Missing required fields"}), 400

    # Defaults
    status = "pending"
    credits = 0

    # --- Hashing the data with hashlib ---
    # Combine the data fields into a single string
    data_to_hash = f"{username}{trees}{location}{date}{credits}{file.filename}"
    
    # Create the hash using SHA-256
    hash_val = hashlib.sha256(data_to_hash.encode()).hexdigest()
    # --- End of hashing ---

    # Save the file
    image_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(image_path)
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        created_at = datetime.now().isoformat()

        cursor.execute("""
            INSERT INTO projects (username, trees, location, date, hash, status, credits, image_path, uploaded_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (username, trees, location, date, hash_val, status, credits, image_path, username, created_at))

        conn.commit()
        new_id = cursor.lastrowid

        return jsonify({
            "id": new_id,
            "username": username,
            "trees": trees,
            "location": location,
            "date": date,
            "hash": hash_val,
            "status": status,
            "credits": credits,
            "image_path": image_path
        }), 201

    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()

@app.route('/student/status', methods=['GET'])
def student_status():
    """Get all certificate records for a student (name + USN)"""
    username = request.args.get('username')
    usn = request.args.get('usn')  # stored in location column

    if not username or not usn:
        return jsonify({"error": "Missing username or usn"}), 400

    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, username, trees, location, date, hash, status, approved,
                   recruiter_access, approved_at, blockchain_tx_hash
            FROM projects
            WHERE username = ? AND location = ?
            ORDER BY id DESC
        """, (username, usn))

        rows = cursor.fetchall()
        records = []
        for row in rows:
            records.append({
                "id": row[0],
                "student_name": row[1],
                "performance": row[2],
                "usn": row[3],
                "date": row[4],
                "hash": row[5],
                "status": row[6],
                "approved": bool(row[7]),
                "recruiter_access": bool(row[8]),
                "approved_at": row[9],
                "blockchain_tx_hash": row[10]
            })

        return jsonify({"success": True, "records": records}), 200

    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/admin')
def admin_dashboard():
    """Admin dashboard page"""
    return render_template('admin.html')

@app.route('/admin/stats', methods=['GET'])
def admin_stats():
    """Get database statistics"""
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Total users
        cursor.execute("SELECT COUNT(*) FROM users")
        total_users = cursor.fetchone()[0]
        
        # Users by role
        cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'university'")
        university_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'student'")
        student_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'employer'")
        employer_count = cursor.fetchone()[0]
        
        # Total certificates
        cursor.execute("SELECT COUNT(*) FROM projects")
        total_certificates = cursor.fetchone()[0]
        
        return jsonify({
            "total_users": total_users,
            "university_count": university_count,
            "student_count": student_count,
            "employer_count": employer_count,
            "total_certificates": total_certificates
        }), 200
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/admin/users', methods=['GET'])
def admin_get_users():
    """Get all users"""
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, username, role, created_at FROM users")
        users = cursor.fetchall()
        
        users_list = []
        for user in users:
            users_list.append({
                "id": user[0],
                "username": user[1],
                "role": user[2],
                "created_at": user[3]
            })
        
        return jsonify(users_list), 200
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/admin/certificates', methods=['GET'])
def admin_get_certificates():
    """Get all certificates"""
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, username, trees, location, date, hash, status, credits FROM projects")
        certs = cursor.fetchall()
        
        certs_list = []
        for cert in certs:
            certs_list.append({
                "id": cert[0],
                "username": cert[1],
                "trees": cert[2],
                "location": cert[3],
                "date": cert[4],
                "hash": cert[5],
                "status": cert[6],
                "credits": cert[7]
            })
        
        return jsonify(certs_list), 200
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/admin/add-user', methods=['POST'])
def admin_add_user():
    """Add a new user"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    role = data.get('role')
    
    if not username or not password or not role:
        return jsonify({"success": False, "message": "Missing fields"}), 400
    
    hashed_password = hashlib.sha256(password.encode()).hexdigest()
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO users (username, password, role)
            VALUES (?, ?, ?)
        """, (username, hashed_password, role))
        
        conn.commit()
        return jsonify({"success": True, "message": "User added successfully"}), 200
        
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "Username already exists"}), 400
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/admin/update-password', methods=['POST'])
def admin_update_password():
    """Update user password"""
    data = request.get_json()
    user_id = data.get('user_id')
    password = data.get('password')
    
    if not user_id or not password:
        return jsonify({"success": False, "message": "Missing fields"}), 400
    
    hashed_password = hashlib.sha256(password.encode()).hexdigest()
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE users SET password = ? WHERE id = ?
        """, (hashed_password, user_id))
        
        conn.commit()
        
        if cursor.rowcount > 0:
            return jsonify({"success": True, "message": "Password updated"}), 200
        else:
            return jsonify({"success": False, "message": "User not found"}), 404
        
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/admin/delete-user', methods=['POST'])
def admin_delete_user():
    """Delete a user"""
    data = request.get_json()
    user_id = data.get('user_id')
    
    if not user_id:
        return jsonify({"success": False, "message": "Missing user_id"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        
        if cursor.rowcount > 0:
            return jsonify({"success": True, "message": "User deleted"}), 200
        else:
            return jsonify({"success": False, "message": "User not found"}), 404
        
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/admin/delete-certificate', methods=['POST'])
def admin_delete_certificate():
    """Delete a certificate"""
    data = request.get_json()
    cert_id = data.get('cert_id')
    
    if not cert_id:
        return jsonify({"success": False, "message": "Missing cert_id"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM projects WHERE id = ?", (cert_id,))
        conn.commit()
        
        if cursor.rowcount > 0:
            return jsonify({"success": True, "message": "Certificate deleted"}), 200
        else:
            return jsonify({"success": False, "message": "Certificate not found"}), 404
        
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/download-certificate', methods=['GET'])
def download_certificate():
    """Download certificate by hash"""
    cert_hash = request.args.get('hash')
    
    if not cert_hash:
        return jsonify({"error": "Missing hash parameter"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Find certificate by hash
        cursor.execute("SELECT image_path, username FROM projects WHERE hash = ? AND approved = 1", (cert_hash,))
        result = cursor.fetchone()
        
        if not result:
            return jsonify({"error": "Certificate not found or not approved"}), 404
        
        image_path, username = result
        
        # Check if file exists
        if not os.path.exists(image_path):
            return jsonify({"error": "File not found"}), 404
        
        # Send file
        return send_file(
            image_path,
            as_attachment=True,
            download_name=f"{username}_certificate.jpg"
        )
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/admin/certificates-pending', methods=['GET'])
def admin_get_pending_certificates():
    """Get all pending certificates for approval"""
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, username, trees, location, date, hash, status, credits, image_path, approved
            FROM projects WHERE approved = 0 ORDER BY id DESC
        """)
        certs = cursor.fetchall()
        
        certs_list = []
        for cert in certs:
            certs_list.append({
                "id": cert[0],
                "username": cert[1],
                "trees": cert[2],
                "location": cert[3],
                "date": cert[4],
                "hash": cert[5],
                "status": cert[6],
                "credits": cert[7],
                "image_path": cert[8],
                "approved": cert[9]
            })
        
        return jsonify(certs_list), 200
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/admin/approve-certificate', methods=['POST'])
def admin_approve_certificate():
    """University approves a certificate"""
    data = request.get_json()
    cert_id = data.get('cert_id')
    university_username = data.get('university_username')
    
    if not cert_id or not university_username:
        return jsonify({"success": False, "message": "Missing fields"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        approved_at = datetime.now().isoformat()
        
        cursor.execute("""
            UPDATE projects 
            SET approved = 1,
                approved_by = ?,
                approved_at = ?,
                recruiter_access = 1,
                status = 'approved'
            WHERE id = ?
        """, (university_username, approved_at, cert_id))
        
        conn.commit()
        
        if cursor.rowcount > 0:
            return jsonify({
                "success": True, 
                "message": "Certificate approved successfully"
            }), 200
        else:
            return jsonify({"success": False, "message": "Certificate not found"}), 404
        
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/admin/reject-certificate', methods=['POST'])
def admin_reject_certificate():
    """University rejects a certificate"""
    data = request.get_json()
    cert_id = data.get('cert_id')
    
    if not cert_id:
        return jsonify({"success": False, "message": "Missing cert_id"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE projects 
            SET status = 'rejected'
            WHERE id = ?
        """, (cert_id,))
        
        conn.commit()
        
        if cursor.rowcount > 0:
            return jsonify({"success": True, "message": "Certificate rejected"}), 200
        else:
            return jsonify({"success": False, "message": "Certificate not found"}), 404
        
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/admin/push-to-blockchain', methods=['POST'])
def admin_push_to_blockchain():
    """University pushes approved certificate to blockchain"""
    data = request.get_json()
    cert_id = data.get('cert_id')
    tx_hash = data.get('tx_hash')  # Transaction hash from blockchain
    
    if not cert_id or not tx_hash:
        return jsonify({"success": False, "message": "Missing fields"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE projects 
            SET blockchain_tx_hash = ?, recruiter_access = 1
            WHERE id = ? AND approved = 1
        """, (tx_hash, cert_id))
        
        conn.commit()
        
        if cursor.rowcount > 0:
            return jsonify({
                "success": True, 
                "message": "Certificate pushed to blockchain successfully"
            }), 200
        else:
            return jsonify({
                "success": False, 
                "message": "Certificate not found or not approved"
            }), 404
        
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/verify-certificate', methods=['GET'])
def verify_certificate():
    """Recruiter verifies and views certificate details"""
    cert_hash = request.args.get('hash')
    
    if not cert_hash:
        return jsonify({"error": "Missing hash parameter"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Get certificate details
        cursor.execute("""
            SELECT id, username, trees, location, date, hash, approved, 
                   approved_by, approved_at, blockchain_tx_hash
            FROM projects 
            WHERE hash = ? AND approved = 1 AND recruiter_access = 1
        """, (cert_hash,))
        
        result = cursor.fetchone()
        
        if not result:
            return jsonify({"error": "Certificate not found or not verified"}), 404
        
        return jsonify({
            "id": result[0],
            "student_name": result[1],
            "performance": result[2],
            "location": result[3],
            "date": result[4],
            "hash": result[5],
            "approved": result[6],
            "approved_by": result[7],
            "approved_at": result[8],
            "blockchain_tx_hash": result[9]
        }), 200
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()

# ============= UNIVERSITY ENDPOINTS =============

@app.route('/university/upload', methods=['POST'])
def university_upload_certificate():
    """University uploads a certificate for a student"""
    data = request.form
    file = request.files.get('certificate')
    
    student_name = data.get('student_name')
    performance = data.get('performance')
    location = data.get('location')
    cert_date = data.get('cert_date')
    university_username = data.get('university_username')
    
    if not file or not student_name or not performance or not location or not cert_date or not university_username:
        return jsonify({"error": "Missing required fields"}), 400
    
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    # Create hash
    data_to_hash = f"{student_name}{performance}{location}{cert_date}{file.filename}"
    hash_val = hashlib.sha256(data_to_hash.encode()).hexdigest()
    
    # Save file
    filename = f"{student_name}_{hash_val[:8]}.jpg"
    image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(image_path)
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        created_at = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT INTO projects (username, trees, location, date, hash, status, credits, image_path, uploaded_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (student_name, int(performance), location, cert_date, hash_val, 'pending', 0, image_path, university_username, created_at))
        
        conn.commit()
        new_id = cursor.lastrowid
        
        return jsonify({
            "success": True,
            "id": new_id,
            "hash": hash_val,
            "message": "Certificate uploaded successfully"
        }), 201
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/university/certificates', methods=['GET'])
def university_get_certificates():
    """Get all certificates for university"""
    university_username = request.args.get('university')
    
    if not university_username:
        return jsonify({"error": "Missing university parameter"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Show all certificates (student uploads + university uploads)
        cursor.execute("""
            SELECT id, username, trees, location, date, hash, status, approved, approved_by, approved_at, image_path, uploaded_by
            FROM projects 
            ORDER BY id DESC
        """)
        
        certs = cursor.fetchall()
        
        certs_list = []
        for cert in certs:
            certs_list.append({
                "id": cert[0],
                "student_name": cert[1],
                "performance": cert[2],
                "location": cert[3],
                "date": cert[4],
                "hash": cert[5],
                "status": cert[6],
                "approved": cert[7],
                "approved_by": cert[8],
                "approved_at": cert[9],
                "image_path": cert[10],
                "uploaded_by": cert[11]
            })
        
        return jsonify(certs_list), 200
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()


@app.route('/university/view-certificate', methods=['GET'])
def university_view_certificate():
    """University views certificate image"""
    cert_id = request.args.get('id')
    
    if not cert_id:
        return jsonify({"error": "Missing certificate ID"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Get certificate by ID
        cursor.execute(
            "SELECT image_path, username FROM projects WHERE id = ?",
            (cert_id,)
        )
        result = cursor.fetchone()
        
        if not result:
            return jsonify({"error": "Certificate not found"}), 404
        
        image_path, username = result
        
        # Check if file exists
        if not os.path.exists(image_path):
            return jsonify({"error": "File not found"}), 404
        
        # Send file
        return send_file(
            image_path,
            as_attachment=False,
            download_name=f"{username}_certificate.jpg"
        )
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/university/download-certificate', methods=['GET'])
def university_download_certificate():
    """University downloads certificate"""
    cert_id = request.args.get('id')
    
    if not cert_id:
        return jsonify({"error": "Missing certificate ID"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Get certificate by ID
        cursor.execute(
            "SELECT image_path, username FROM projects WHERE id = ?",
            (cert_id,)
        )
        result = cursor.fetchone()
        
        if not result:
            return jsonify({"error": "Certificate not found"}), 404
        
        image_path, username = result
        
        # Check if file exists
        if not os.path.exists(image_path):
            return jsonify({"error": "File not found"}), 404
        
        # Send file as attachment
        return send_file(
            image_path,
            as_attachment=True,
            download_name=f"{username}_certificate.jpg"
        )
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()
@app.route('/university/approve', methods=['POST'])
def university_approve_certificate():
    """University approves a certificate"""
    data = request.get_json()
    cert_id = data.get('cert_id')
    university_username = data.get('university_username')
    tx_hash = data.get('tx_hash')
    
    if not cert_id or not university_username:
        return jsonify({"success": False, "message": "Missing fields"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        approved_at = datetime.now().isoformat()
        
        cursor.execute("""
            UPDATE projects 
            SET approved = 1,
                approved_by = ?,
                approved_at = ?,
                blockchain_tx_hash = ?,
                recruiter_access = 1,
                status = 'approved'
            WHERE id = ?
        """, (university_username, approved_at, tx_hash, cert_id))
        
        conn.commit()
        
        if cursor.rowcount > 0:
            return jsonify({
                "success": True, 
                "message": "Certificate approved successfully"
            }), 200
        else:
            return jsonify({"success": False, "message": "Certificate not found"}), 404
            
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/university/reject', methods=['POST'])
def university_reject_certificate():
    """University rejects a certificate"""
    data = request.get_json()
    cert_id = data.get('cert_id')
    
    if not cert_id:
        return jsonify({"success": False, "message": "Missing cert_id"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE projects 
            SET status = 'rejected'
            WHERE id = ?
        """, (cert_id,))
        
        conn.commit()
        
        if cursor.rowcount > 0:
            return jsonify({"success": True, "message": "Certificate rejected"}), 200
        else:
            return jsonify({"success": False, "message": "Certificate not found"}), 404
        
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/university/delete', methods=['POST'])
def university_delete_certificate():
    """University deletes a certificate"""
    data = request.get_json()
    cert_id = data.get('cert_id')
    
    if not cert_id:
        return jsonify({"success": False, "message": "Missing cert_id"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Delete the certificate
        cursor.execute("DELETE FROM projects WHERE id = ?", (cert_id,))
        
        conn.commit()
        
        if cursor.rowcount > 0:
            return jsonify({"success": True, "message": "Certificate deleted successfully"}), 200
        else:
            return jsonify({"success": False, "message": "Certificate not found"}), 404
        
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

# Simple in-memory blockchain storage for certificates
blockchain_storage = {}
blockchain_counter = 0

@app.route('/university/blockchain-upload', methods=['POST'])
def university_blockchain_upload():
    """Upload approved certificate to blockchain"""
    global blockchain_counter
    
    data = request.get_json()
    cert_id = data.get('cert_id')
    university_username = data.get('university_username')
    wallet_address = data.get('wallet_address')
    
    if not cert_id or not university_username:
        return jsonify({"success": False, "message": "Missing fields"}), 400
    
    if not wallet_address:
        return jsonify({"success": False, "message": "Wallet not connected"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Get certificate details
        cursor.execute("""
            SELECT id, username, trees, location, date, hash, approved, blockchain_tx_hash
            FROM projects 
            WHERE id = ? AND approved = 1
        """, (cert_id,))
        
        result = cursor.fetchone()
        
        if not result:
            return jsonify({"success": False, "message": "Certificate not found or not approved"}), 404
        
        cert_id_val, student_name, performance, location, cert_date, cert_hash, approved, tx_hash = result
        
        # Simulate blockchain storage (like SimpleHashStorage.sol)
        blockchain_counter += 1
        blockchain_id = blockchain_counter
        
        # Store data to blockchain (simulated) with wallet info
        blockchain_data = {
            "id": blockchain_id,
            "student_name": student_name,
            "performance": performance,
            "location": location,
            "date": cert_date,
            "hash": cert_hash,
            "uploaded_by": university_username,
            "wallet_address": wallet_address,
            "timestamp": datetime.now().isoformat(),
            "blockchain_tx_hash": tx_hash if 'tx_hash' in locals() and tx_hash else None
        }
        
        blockchain_storage[blockchain_id] = blockchain_data
        
        # Generate blockchain TX hash (simulated Keccak-256 like in Solidity)
        import hashlib
        blockchain_tx = hashlib.sha256(
            f"{student_name}{performance}{location}{cert_date}{cert_hash}{wallet_address}".encode()
        ).hexdigest()
        
        # Update the blockchain_data with the generated TX hash
        blockchain_data["blockchain_tx_hash"] = blockchain_tx
        blockchain_storage[blockchain_id] = blockchain_data
        
        # Update database with blockchain info
        cursor.execute("""
            UPDATE projects 
            SET blockchain_tx_hash = ?, recruiter_access = 1
            WHERE id = ?
        """, (blockchain_tx, cert_id))
        
        conn.commit()
        
        return jsonify({
            "success": True, 
            "message": "Certificate uploaded to blockchain successfully",
            "blockchain_id": blockchain_id,
            "blockchain_tx_hash": blockchain_tx
        }), 200
        
    except sqlite3.Error as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/university/blockchain-view', methods=['GET'])
def university_blockchain_view():
    """University views certificate in blockchain"""
    blockchain_id = request.args.get('id')
    
    if not blockchain_id:
        return jsonify({"error": "Missing blockchain ID"}), 400
    
    try:
        blockchain_id = int(blockchain_id)
        if blockchain_id in blockchain_storage:
            return jsonify({
                "success": True,
                "data": blockchain_storage[blockchain_id]
            }), 200
        else:
            return jsonify({"error": "Certificate not found in blockchain"}), 404
    except (ValueError, KeyError):
        return jsonify({"error": "Invalid blockchain ID"}), 400

@app.route('/university/blockchain-list', methods=['GET'])
def university_blockchain_list():
    """Get all certificates stored in blockchain"""
    try:
        certificates = list(blockchain_storage.values())
        return jsonify({
            "success": True,
            "count": len(certificates),
            "certificates": certificates
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/university/student-requests', methods=['GET'])
def university_student_requests():
    """Get pending requests from students for a university"""
    university_username = request.args.get('university')
    
    if not university_username:
        return jsonify({"error": "Missing university parameter"}), 400
    
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Get all pending certificates for university approval
        cursor.execute("""
            SELECT id, username, trees, location, date, hash, status
            FROM projects 
            WHERE status = 'pending'
            ORDER BY id DESC
        """)
        
        requests = cursor.fetchall()
        
        requests_list = []
        for req in requests:
            requests_list.append({
                "id": req[0],
                "student_name": req[1],
                "performance": req[2],
                "location": req[3],
                "date": req[4],
                "hash": req[5],
                "status": req[6]
            })
        
        return jsonify(requests_list), 200
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()


if __name__ == '__main__':
    app.run(debug=True)
