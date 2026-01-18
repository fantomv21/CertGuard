import sqlite3
import hashlib

# Database file
DB_FILE = 'blue_carbon.db'

def hash_password(password):
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def create_users_table():
    """Create users table and add default users"""
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Insert default users
        default_users = [
            ('university', 'university123', 'university'),
            ('student', 'student123', 'student'),
            ('employer', 'employer123', 'employer'),
            ('admin', 'admin123', 'admin')
        ]
        
        for username, password, role in default_users:
            try:
                cursor.execute("""
                    INSERT INTO users (username, password, role)
                    VALUES (?, ?, ?)
                """, (username, hash_password(password), role))
            except sqlite3.IntegrityError:
                print(f"User '{username}' already exists, skipping...")
        
        conn.commit()
        print("✅ Users table created successfully!")
        print("\nDefault credentials:")
        print("1. University - username: university, password: university123")
        print("2. Student - username: student, password: student123")
        print("3. Employer - username: employer, password: employer123")
        print("4. Admin - username: admin, password: admin123")
        
    except sqlite3.Error as e:
        print(f"Error creating users table: {e}")
    
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    create_users_table()
