import os
import json
from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
import sqlite3
import hashlib # Import the hashlib library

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

        cursor.execute("""
            INSERT INTO projects (username, trees, location, date, hash, status, credits, image_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (username, trees, location, date, hash_val, status, credits, image_path))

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
        cursor.execute("SELECT image_path, username FROM projects WHERE hash = ?", (cert_hash,))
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
            as_attachment=True,
            download_name=f"{username}_certificate.jpg"
        )
        
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()


if __name__ == '__main__':
    app.run(debug=True)
