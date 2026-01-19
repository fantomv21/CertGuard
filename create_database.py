import sqlite3

# Define the name of your database file
# It will be created in the same folder as your Python script
DB_FILE = 'blue_carbon.db'

# Define the table structure using a SQL command
# The `IF NOT EXISTS` part is a good practice, it prevents errors if you run the script more than once.
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL,
    trees INTEGER NOT NULL,
    location TEXT NOT NULL,
    date TEXT NOT NULL,
    hash TEXT NOT NULL,
    status TEXT NOT NULL,
    credits INTEGER NOT NULL,
    image_path TEXT,
    uploaded_by TEXT,
    approved INTEGER DEFAULT 0,
    approved_by TEXT,
    approved_at TEXT,
    blockchain_tx_hash TEXT,
    recruiter_access INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

def create_table():
    """Connects to the database and creates the 'projects' table."""
    conn = None
    try:
        # Connect to the database file
        conn = sqlite3.connect(DB_FILE)
        
        # Create a cursor object to execute SQL commands
        cursor = conn.cursor()
        
        # Execute the SQL command
        cursor.execute(CREATE_TABLE_SQL)
        
        # Commit the changes to the database
        conn.commit()
        
        print("Table 'projects' created successfully!")
        
    except sqlite3.Error as e:
        # Handle any errors that might occur
        print(f"Error creating table: {e}")
        
    finally:
        # Ensure the database connection is closed
        if conn:
            conn.close()

if __name__ == '__main__':
    create_table()