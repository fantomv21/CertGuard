import os
import json
from flask import Flask, request, jsonify, render_template
import sqlite3
import hashlib # Import the hashlib library

# Make sure you have your other files like create_database.py
from create_database import create_table

DB_FILE = "blue_carbon.db"
app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Ensure table exists
create_table()

# A simple route to confirm the server is working
@app.route('/')
def home():
    return render_template('index.html')

# Add this to app.py so Python knows about the blockchain page
@app.route('/blockchain')
def blockchain():
    return render_template('blockchain.html')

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


if __name__ == '__main__':
    app.run(debug=True)
