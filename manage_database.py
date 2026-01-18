import sqlite3
import hashlib
from datetime import datetime

DB_FILE = 'blue_carbon.db'

def hash_password(password):
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def clear_screen():
    """Clear the console"""
    import os
    os.system('cls' if os.name == 'nt' else 'clear')

def view_all_users():
    """Display all users in the database"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, username, role, created_at FROM users")
    users = cursor.fetchall()
    
    print("\n" + "="*80)
    print("👥 ALL USERS IN DATABASE")
    print("="*80)
    print(f"{'ID':<5} {'Username':<20} {'Role':<15} {'Created At':<20}")
    print("-"*80)
    
    if users:
        for user in users:
            print(f"{user[0]:<5} {user[1]:<20} {user[2]:<15} {user[3]:<20}")
    else:
        print("No users found in database.")
    
    print("="*80 + "\n")
    conn.close()

def add_new_user():
    """Add a new user to the database"""
    print("\n" + "="*80)
    print("➕ ADD NEW USER")
    print("="*80)
    
    username = input("Enter username: ").strip()
    password = input("Enter password: ").strip()
    print("\nSelect role:")
    print("1. University")
    print("2. Student")
    print("3. Employer")
    role_choice = input("Enter choice (1-3): ").strip()
    
    role_map = {'1': 'university', '2': 'student', '3': 'employer'}
    role = role_map.get(role_choice)
    
    if not role:
        print("❌ Invalid role selection!")
        return
    
    if not username or not password:
        print("❌ Username and password cannot be empty!")
        return
    
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO users (username, password, role)
            VALUES (?, ?, ?)
        """, (username, hash_password(password), role))
        
        conn.commit()
        print(f"✅ User '{username}' added successfully as {role}!")
    except sqlite3.IntegrityError:
        print(f"❌ Username '{username}' already exists!")
    except sqlite3.Error as e:
        print(f"❌ Error: {e}")
    finally:
        conn.close()

def delete_user():
    """Delete a user from the database"""
    view_all_users()
    
    user_id = input("Enter User ID to delete (or 'cancel' to go back): ").strip()
    
    if user_id.lower() == 'cancel':
        return
    
    if not user_id.isdigit():
        print("❌ Invalid ID!")
        return
    
    confirm = input(f"⚠️ Are you sure you want to delete user ID {user_id}? (yes/no): ").strip().lower()
    
    if confirm != 'yes':
        print("❌ Deletion cancelled.")
        return
    
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    try:
        cursor.execute("DELETE FROM users WHERE id = ?", (int(user_id),))
        
        if cursor.rowcount > 0:
            conn.commit()
            print(f"✅ User ID {user_id} deleted successfully!")
        else:
            print(f"❌ User ID {user_id} not found!")
    except sqlite3.Error as e:
        print(f"❌ Error: {e}")
    finally:
        conn.close()

def update_user_password():
    """Update user password"""
    view_all_users()
    
    user_id = input("Enter User ID to update password (or 'cancel' to go back): ").strip()
    
    if user_id.lower() == 'cancel':
        return
    
    if not user_id.isdigit():
        print("❌ Invalid ID!")
        return
    
    new_password = input("Enter new password: ").strip()
    
    if not new_password:
        print("❌ Password cannot be empty!")
        return
    
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            UPDATE users SET password = ? WHERE id = ?
        """, (hash_password(new_password), int(user_id)))
        
        if cursor.rowcount > 0:
            conn.commit()
            print(f"✅ Password updated successfully for User ID {user_id}!")
        else:
            print(f"❌ User ID {user_id} not found!")
    except sqlite3.Error as e:
        print(f"❌ Error: {e}")
    finally:
        conn.close()

def view_all_certificates():
    """Display all certificates in the database"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, username, trees, location, date, status, credits, hash 
        FROM projects
    """)
    projects = cursor.fetchall()
    
    print("\n" + "="*120)
    print("📜 ALL CERTIFICATES IN DATABASE")
    print("="*120)
    print(f"{'ID':<5} {'Name':<15} {'CGPA':<8} {'USN':<15} {'Date':<12} {'Status':<10} {'Credits':<8} {'Hash':<20}")
    print("-"*120)
    
    if projects:
        for proj in projects:
            hash_short = proj[7][:16] + "..." if proj[7] else "N/A"
            print(f"{proj[0]:<5} {proj[1]:<15} {proj[2]:<8} {proj[3]:<15} {proj[4]:<12} {proj[5]:<10} {proj[6]:<8} {hash_short:<20}")
    else:
        print("No certificates found in database.")
    
    print("="*120 + "\n")
    conn.close()

def delete_certificate():
    """Delete a certificate from the database"""
    view_all_certificates()
    
    cert_id = input("Enter Certificate ID to delete (or 'cancel' to go back): ").strip()
    
    if cert_id.lower() == 'cancel':
        return
    
    if not cert_id.isdigit():
        print("❌ Invalid ID!")
        return
    
    confirm = input(f"⚠️ Are you sure you want to delete certificate ID {cert_id}? (yes/no): ").strip().lower()
    
    if confirm != 'yes':
        print("❌ Deletion cancelled.")
        return
    
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    try:
        cursor.execute("DELETE FROM projects WHERE id = ?", (int(cert_id),))
        
        if cursor.rowcount > 0:
            conn.commit()
            print(f"✅ Certificate ID {cert_id} deleted successfully!")
        else:
            print(f"❌ Certificate ID {cert_id} not found!")
    except sqlite3.Error as e:
        print(f"❌ Error: {e}")
    finally:
        conn.close()

def show_database_stats():
    """Show database statistics"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Count users by role
    cursor.execute("SELECT role, COUNT(*) FROM users GROUP BY role")
    user_stats = cursor.fetchall()
    
    # Count total certificates
    cursor.execute("SELECT COUNT(*) FROM projects")
    total_certs = cursor.fetchone()[0]
    
    # Count by status
    cursor.execute("SELECT status, COUNT(*) FROM projects GROUP BY status")
    cert_stats = cursor.fetchall()
    
    print("\n" + "="*80)
    print("📊 DATABASE STATISTICS")
    print("="*80)
    
    print("\n👥 Users by Role:")
    for role, count in user_stats:
        print(f"  {role.capitalize()}: {count}")
    
    print(f"\n📜 Total Certificates: {total_certs}")
    
    if cert_stats:
        print("  Certificates by Status:")
        for status, count in cert_stats:
            print(f"    {status.capitalize()}: {count}")
    
    print("="*80 + "\n")
    conn.close()

def main_menu():
    """Display main menu"""
    while True:
        print("\n" + "="*80)
        print("🗄️  DATABASE MANAGEMENT SYSTEM")
        print("="*80)
        print("\n👥 USER MANAGEMENT:")
        print("  1. View All Users")
        print("  2. Add New User")
        print("  3. Update User Password")
        print("  4. Delete User")
        
        print("\n📜 CERTIFICATE MANAGEMENT:")
        print("  5. View All Certificates")
        print("  6. Delete Certificate")
        
        print("\n📊 STATISTICS:")
        print("  7. Show Database Statistics")
        
        print("\n🚪 EXIT:")
        print("  8. Exit")
        
        print("="*80)
        choice = input("\nEnter your choice (1-8): ").strip()
        
        if choice == '1':
            view_all_users()
        elif choice == '2':
            add_new_user()
        elif choice == '3':
            update_user_password()
        elif choice == '4':
            delete_user()
        elif choice == '5':
            view_all_certificates()
        elif choice == '6':
            delete_certificate()
        elif choice == '7':
            show_database_stats()
        elif choice == '8':
            print("\n👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice! Please enter 1-8.")
        
        input("\nPress Enter to continue...")

if __name__ == '__main__':
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\n\n👋 Exiting...")
    except Exception as e:
        print(f"\n❌ Error: {e}")
