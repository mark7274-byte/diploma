import sqlite3
import os
import sys
import json
from datetime import datetime, timedelta
import re

DB_NAME = "app.db"


def _load_turso_config():
    """Look for turso_config.json next to the script or executable."""
    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(base, "turso_config.json")
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            return json.load(f)
    return None


_connection = None

def get_connection():
    global _connection
    if _connection is not None:
        return _connection

    config = _load_turso_config()
    if config:
        import libsql
        # Direct connection — no local replica until corruption issue resolved
        _connection = libsql.connect(
            config["url"],
            auth_token=config["auth_token"],
        )
    else:
        _connection = sqlite3.connect(DB_NAME, timeout=10.0)
        _connection.execute("PRAGMA journal_mode=WAL")
        _connection.execute("PRAGMA foreign_keys=ON")

    return _connection

def _exec(sql, params=()):
    """Execute a query, auto-recovering if the replica is corrupted."""
    global _connection
    for attempt in range(2):
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(sql, params)
            return cur
        except ValueError as e:
            if "malformed" in str(e) and attempt == 0:
                _reset_replica()
                _connection = None  # force reconnect
            else:
                raise

def init_db():
    """Initialize database with proper relational schema + security enhancements"""
    conn = get_connection()
    cur = conn.cursor()
        
    # Users table (ENHANCED with security fields)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        email TEXT,
        email_verified INTEGER DEFAULT 0,
        full_name TEXT,
        timezone TEXT DEFAULT 'UTC',
        theme TEXT DEFAULT 'dark',
        notifications_enabled INTEGER DEFAULT 1,
        last_login TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
        
    # Login attempts table (NEW)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS login_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        ip_address TEXT,
        success INTEGER DEFAULT 0
    )
    """)
        
    # User sessions table (NEW)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS user_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        session_token TEXT UNIQUE NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expires_at TIMESTAMP NOT NULL,
        last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        ip_address TEXT,
        user_agent TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
        
    # Password reset tokens table (NEW)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS password_reset_tokens (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        token TEXT UNIQUE NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expires_at TIMESTAMP NOT NULL,
        used INTEGER DEFAULT 0,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
        
    # Projects table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        status TEXT DEFAULT 'active',
        owner_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (owner_id) REFERENCES users(id)
    )
    """)
        
    # Project members table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS project_members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        role TEXT DEFAULT 'viewer',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        UNIQUE(project_id, user_id)
    )
    """)
        
    # Test cases table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS test_cases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        steps TEXT,
        expected TEXT,
        priority TEXT DEFAULT 'medium',
        status TEXT DEFAULT 'draft',
        tags TEXT,
        created_by INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY (created_by) REFERENCES users(id)
    )
    """)
        
    # Test executions table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS executions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_case_id INTEGER NOT NULL,
        executed_by INTEGER NOT NULL,
        result TEXT NOT NULL,
        notes TEXT,
        duration INTEGER DEFAULT 0,
        executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
        FOREIGN KEY (executed_by) REFERENCES users(id)
    )
    """)
        
    # Comments table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_case_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
        
    # Attachments table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS attachments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_case_id INTEGER NOT NULL,
        filename TEXT NOT NULL,
        filepath TEXT,
        user_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
        
    # Activity log table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS activity_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        action TEXT NOT NULL,
        details TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
        
    # Test suites table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS test_suites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        description TEXT,
        created_by INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY (created_by) REFERENCES users(id)
    )
    """)
        
    # Suite members table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS suite_members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        suite_id INTEGER NOT NULL,
        test_case_id INTEGER NOT NULL,
        FOREIGN KEY (suite_id) REFERENCES test_suites(id) ON DELETE CASCADE,
        FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
        UNIQUE(suite_id, test_case_id)
    )
    """)
        
    # Migrations - safe to run every startup
    try:
        cur.execute("ALTER TABLE attachments ADD COLUMN filepath TEXT")
    except Exception:
        pass  # column already exists

    # Create indexes
    cur.execute("CREATE INDEX IF NOT EXISTS idx_test_cases_project ON test_cases(project_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_test_cases_status ON test_cases(status)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_test_cases_priority ON test_cases(priority)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_executions_test ON executions(test_case_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_comments_test ON comments(test_case_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_project_members ON project_members(project_id, user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_sessions_token ON user_sessions(session_token)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_login_attempts ON login_attempts(username, attempted_at)")
        
    conn.commit()


# ---------- SECURITY HELPERS ----------
def hash_password(password):
    """Hash a password for storing"""
    import bcrypt
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')


def verify_password(password, hashed):
    import bcrypt
    """Verify a password against its hash"""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except:
        return False


def validate_password(password):
    """Validate password strength"""
    errors = []
    
    if len(password) < 8:
        errors.append("Password must be at least 8 characters")
    
    if not re.search(r"[A-Z]", password):
        errors.append("Password must contain uppercase letter")
    
    if not re.search(r"[a-z]", password):
        errors.append("Password must contain lowercase letter")
    
    if not re.search(r"\d", password):
        errors.append("Password must contain a number")
    
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        errors.append("Password must contain special character")
    
    return errors  # Empty list = valid


def check_account_locked(username):
    """Check if account is locked due to failed attempts"""
    conn = get_connection()
    cur = conn.cursor()
        
    # Count failed attempts in last 15 minutes
    cur.execute("""
        SELECT COUNT(*) FROM login_attempts 
        WHERE username = ? 
        AND success = 0 
        AND attempted_at > datetime('now', '-15 minutes')
    """, (username,))
        
    failed_count = cur.fetchone()[0]
        
    if failed_count >= 5:
        return True, "Account locked. Try again in 15 minutes."
        
    return False, None


def record_login_attempt(username, success, ip_address=None):
    """Record a login attempt"""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO login_attempts (username, success, ip_address)
        VALUES (?, ?, ?)
    """, (username, 1 if success else 0, ip_address))
        
    # Clean old attempts (> 24 hours)
    cur.execute("""
        DELETE FROM login_attempts 
        WHERE attempted_at < datetime('now', '-1 day')
    """)
        
    conn.commit()


# ---------- SESSION MANAGEMENT ----------
import secrets

def create_session(user_id, ip_address=None, user_agent=None):
    """Create a new session for user"""
    token = secrets.token_urlsafe(32)
    expires_at = (datetime.now() + timedelta(hours=24)).isoformat()
    
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
            INSERT INTO user_sessions 
            (user_id, session_token, expires_at, ip_address, user_agent)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, token, expires_at, ip_address, user_agent))
    conn.commit()
    
    return token


def validate_session(token):
    """Check if session is valid and return user_id"""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT user_id, expires_at FROM user_sessions 
        WHERE session_token = ?
    """, (token,))
        
    result = cur.fetchone()
        
    if not result:
        return None
        
    user_id, expires_at = result
    expires = datetime.fromisoformat(str(expires_at).replace(" ", "T"))
        
    if expires < datetime.now():
        # Session expired
        cur.execute("DELETE FROM user_sessions WHERE session_token = ?", (token,))
        conn.commit()
        return None
        
    # Update last activity
    cur.execute("""
        UPDATE user_sessions 
        SET last_activity = CURRENT_TIMESTAMP 
        WHERE session_token = ?
    """, (token,))
    conn.commit()
        
    return user_id


def logout_session(token):
    """Invalidate a session"""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM user_sessions WHERE session_token = ?", (token,))
    conn.commit()


def logout_all_sessions(user_id):
    """Logout user from all devices"""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM user_sessions WHERE user_id = ?", (user_id,))
    conn.commit()


# ---------- PASSWORD RESET ----------
def generate_reset_token(user_id):
    """Generate a password reset token"""
    token = secrets.token_urlsafe(32)
    expires_at = (datetime.now() + timedelta(hours=1)).isoformat()
    
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
            INSERT INTO password_reset_tokens (user_id, token, expires_at)
            VALUES (?, ?, ?)
        """, (user_id, token, expires_at))
    conn.commit()
    
    return token


def validate_reset_token(token):
    """Check if reset token is valid"""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT user_id, expires_at, used FROM password_reset_tokens
        WHERE token = ?
    """, (token,))
        
    result = cur.fetchone()
        
    if not result:
        return None, "Invalid reset token"
        
    user_id, expires_at, used = result
        
    if used:
        return None, "Token already used"
        
    expires = datetime.fromisoformat(str(expires_at).replace(" ", "T"))
    if expires < datetime.now():
        return None, "Token expired"
        
    return user_id, None


def use_reset_token(token, new_password):
    """Use a reset token to change password"""
    user_id, error = validate_reset_token(token)
    
    if error:
        return False, error
    
    # Validate new password
    validation_errors = validate_password(new_password)
    if validation_errors:
        return False, ", ".join(validation_errors)
    
    new_password_hash = hash_password(new_password)
    
    conn = get_connection()
    cur = conn.cursor()
        
    # Update password
    cur.execute("""
        UPDATE users SET password_hash = ?, updated_at = CURRENT_TIMESTAMP 
        WHERE id = ?
    """, (new_password_hash, user_id))
        
    # Mark token as used
    cur.execute("""
        UPDATE password_reset_tokens SET used = 1 WHERE token = ?
    """, (token,))
        
    # Invalidate all sessions
    cur.execute("DELETE FROM user_sessions WHERE user_id = ?", (user_id,))
        
    conn.commit()
    
    return True, "Password reset successfully"


# ---------- AUTH (ENHANCED) ----------
def authenticate(username, password):
    """Authenticate user with enhanced security"""
    # Check if account is locked
    locked, message = check_account_locked(username)
    if locked:
        return None
    
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, username, password_hash FROM users WHERE username=?",
        (username,)
    )
    result = cur.fetchone()
        
    if not result:
        record_login_attempt(username, False)
        return None
        
    user_id, username, password_hash = result
        
    # Verify password
    if verify_password(password, password_hash):
        record_login_attempt(username, True)
            
        # Update last login
        cur.execute("""
            UPDATE users SET last_login = CURRENT_TIMESTAMP 
            WHERE id = ?
        """, (user_id,))
        conn.commit()
            
        return (user_id, username)
    else:
        record_login_attempt(username, False)
        return None


def register_user(username, password, email=""):
    """Register user with password validation and hashing"""
    # Validate password
    validation_errors = validate_password(password)
    if validation_errors:
        return False, validation_errors
    
    # Hash password
    password_hash = hash_password(password)
    
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (username, password_hash, email) VALUES (?, ?, ?)",
            (username, password_hash, email)
        )
        conn.commit()
        return True, []
    except sqlite3.IntegrityError:
        return False, ["Username already exists"]


def get_user_by_id(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, username, email, full_name, timezone, theme, 
               notifications_enabled, last_login
        FROM users WHERE id=?
    """, (user_id,))
    return cur.fetchone()


def update_user_profile(user_id, email=None, full_name=None, timezone=None, 
                       theme=None, notifications_enabled=None):
    """Update user profile with extended fields"""
    conn = get_connection()
    cur = conn.cursor()
        
    updates = []
    params = []
        
    if email is not None:
        updates.append("email = ?")
        params.append(email)
        
    if full_name is not None:
        updates.append("full_name = ?")
        params.append(full_name)
        
    if timezone is not None:
        updates.append("timezone = ?")
        params.append(timezone)
        
    if theme is not None:
        updates.append("theme = ?")
        params.append(theme)
        
    if notifications_enabled is not None:
        updates.append("notifications_enabled = ?")
        params.append(1 if notifications_enabled else 0)
        
    if updates:
        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(user_id)
            
        query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
        cur.execute(query, params)
        conn.commit()


def change_password(user_id, old_password, new_password):
    """Change user password with validation"""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,))
    result = cur.fetchone()
        
    if not result:
        return False, "User not found"
        
    # Verify old password
    if not verify_password(old_password, result[0]):
        return False, "Current password is incorrect"
        
    # Validate new password
    validation_errors = validate_password(new_password)
    if validation_errors:
        return False, ", ".join(validation_errors)
        
    # Hash and update
    new_hash = hash_password(new_password)
    cur.execute("""
        UPDATE users SET password_hash = ?, updated_at = CURRENT_TIMESTAMP 
        WHERE id = ?
    """, (new_hash, user_id))
        
    # Invalidate all other sessions
    logout_all_sessions(user_id)
        
    conn.commit()
    return True, "Password changed successfully"


def search_users(query):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, username, email FROM users 
        WHERE username LIKE ? OR email LIKE ?
    """, (f"%{query}%", f"%{query}%"))
    return cur.fetchall()


# ---------- PROJECTS (unchanged from original) ----------
def create_project(owner_id, name, description=""):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO projects (name, description, owner_id) VALUES (?, ?, ?)",
        (name, description, owner_id)
    )
    project_id = cur.lastrowid
        
    cur.execute(
        "INSERT INTO project_members (project_id, user_id, role) VALUES (?, ?, 'owner')",
        (project_id, owner_id)
    )
        
    cur.execute(
        "INSERT INTO activity_log (project_id, user_id, action, details) VALUES (?, ?, ?, ?)",
        (project_id, owner_id, "create_project", f"Created project: {name}")
    )
        
    conn.commit()
    return project_id


def get_user_projects(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT p.id, p.name, p.description, pm.role, p.status, p.created_at
        FROM projects p
        JOIN project_members pm ON pm.project_id = p.id
        WHERE pm.user_id = ?
        ORDER BY p.created_at DESC
    """, (user_id,))
    return cur.fetchall()


def get_project_info(project_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, description, status, created_at FROM projects WHERE id=?",
        (project_id,)
    )
    return cur.fetchone()


def update_project(project_id, name, description):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE projects SET name=?, description=?, updated_at=? WHERE id=?",
        (name, description, datetime.now().isoformat(), project_id)
    )
    conn.commit()


def archive_project(project_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE projects SET status='archived' WHERE id=?", (project_id,))
    conn.commit()


def get_user_role(user_id, project_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT role FROM project_members WHERE project_id=? AND user_id=?",
        (project_id, user_id)
    )
    result = cur.fetchone()
    return result[0] if result else None


# ---------- PROJECT ACCESS ----------
def get_project_members(project_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT u.id, u.username, u.email, pm.role, pm.created_at
        FROM users u
        JOIN project_members pm ON pm.user_id = u.id
        WHERE pm.project_id = ?
        ORDER BY pm.created_at
    """, (project_id,))
    return cur.fetchall()


def add_project_member(project_id, user_id, role="viewer"):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO project_members (project_id, user_id, role) VALUES (?, ?, ?)",
            (project_id, user_id, role)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False


def remove_project_member(project_id, user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM project_members WHERE project_id=? AND user_id=?",
        (project_id, user_id)
    )
    conn.commit()


def set_project_role(project_id, user_id, role):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE project_members SET role=? WHERE project_id=? AND user_id=?",
        (role, project_id, user_id)
    )
    conn.commit()


# ---------- TEST CASES (unchanged - all existing functions) ----------
def create_test_case(project_id, title, description, steps, expected, priority, tags, created_by):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO test_cases (project_id, title, description, steps, expected, priority, tags, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (project_id, title, description, steps, expected, priority, tags, created_by))
        
    test_id = cur.lastrowid
        
    cur.execute(
        "INSERT INTO activity_log (project_id, user_id, action, details) VALUES (?, ?, ?, ?)",
        (project_id, created_by, "create_test", f"Created test case: {title}")
    )
        
    conn.commit()
    return test_id


def get_test_cases(project_id, status_filter=None, priority_filter=None, tag_filter=None):
    conn = get_connection()
    cur = conn.cursor()
    query = """
        SELECT tc.id, tc.title, tc.priority, tc.status, tc.created_at, u.username
        FROM test_cases tc
        LEFT JOIN users u ON u.id = tc.created_by
        WHERE tc.project_id = ?
    """
    params = [project_id]
        
    if status_filter:
        query += " AND tc.status = ?"
        params.append(status_filter)
    if priority_filter:
        query += " AND tc.priority = ?"
        params.append(priority_filter)
    if tag_filter:
        query += " AND tc.tags LIKE ?"
        params.append(f"%{tag_filter}%")
        
    query += " ORDER BY tc.created_at DESC"
    cur.execute(query, params)
    return cur.fetchall()


def get_test_case_details(test_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT tc.id, tc.project_id, tc.title, tc.description, tc.steps, tc.expected,
               tc.priority, tc.status, tc.created_by, tc.created_at, tc.tags, tc.updated_at, u.username
        FROM test_cases tc
        LEFT JOIN users u ON u.id = tc.created_by
        WHERE tc.id = ?
    """, (test_id,))
    return cur.fetchone()


def update_test_case(test_id, title, description, steps, expected, priority, status, tags):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE test_cases 
        SET title=?, description=?, steps=?, expected=?, priority=?, status=?, tags=?, updated_at=?
        WHERE id=?
    """, (title, description, steps, expected, priority, status, tags, datetime.now().isoformat(), test_id))
    conn.commit()


def delete_test_case(test_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM test_cases WHERE id=?", (test_id,))
    conn.commit()


def search_test_cases(project_id, query):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, title, priority, status
        FROM test_cases
        WHERE project_id = ? AND (title LIKE ? OR description LIKE ? OR tags LIKE ?)
    """, (project_id, f"%{query}%", f"%{query}%", f"%{query}%"))
    return cur.fetchall()


def get_test_cases_by_user(project_id, user_id, status=None, priority=None, tag=None):
    conn = get_connection()
    cur = conn.cursor()
    query = """
        SELECT tc.id, tc.title, tc.priority, tc.status, tc.created_at, u.username
        FROM test_cases tc
        LEFT JOIN users u ON u.id = tc.created_by
        WHERE tc.project_id = ? AND tc.created_by = ?
    """
    params = [project_id, user_id]
        
    if status:
        query += " AND tc.status = ?"
        params.append(status)
    if priority:
        query += " AND tc.priority = ?"
        params.append(priority)
    if tag:
        query += " AND tc.tags LIKE ?"
        params.append(f"%{tag}%")
        
    query += " ORDER BY tc.created_at DESC"
    cur.execute(query, params)
    return cur.fetchall()


def get_recently_updated_test_cases(project_id, status=None, priority=None, tag=None):
    conn = get_connection()
    cur = conn.cursor()
    query = """
        SELECT tc.id, tc.title, tc.priority, tc.status, tc.created_at, u.username
        FROM test_cases tc
        LEFT JOIN users u ON u.id = tc.created_by
        WHERE tc.project_id = ?
    """
    params = [project_id]
        
    if status:
        query += " AND tc.status = ?"
        params.append(status)
    if priority:
        query += " AND tc.priority = ?"
        params.append(priority)
    if tag:
        query += " AND tc.tags LIKE ?"
        params.append(f"%{tag}%")
        
    query += " ORDER BY tc.updated_at DESC LIMIT 50"
    cur.execute(query, params)
    return cur.fetchall()


def update_test_case_priority(test_id, priority):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE test_cases SET priority=?, updated_at=? WHERE id=?",
        (priority, datetime.now().isoformat(), test_id)
    )
    conn.commit()


def update_test_case_status(test_id, status):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE test_cases SET status=?, updated_at=? WHERE id=?",
        (status, datetime.now().isoformat(), test_id)
    )
    conn.commit()


# ---------- EXECUTIONS ----------
def add_execution(test_case_id, executed_by, result, notes, duration=0):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO executions (test_case_id, executed_by, result, notes, duration)
        VALUES (?, ?, ?, ?, ?)
    """, (test_case_id, executed_by, result, notes, duration))
    conn.commit()
    return cur.lastrowid


def get_executions(test_case_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT e.id, e.test_case_id, e.executed_by, e.result, e.notes, e.executed_at, u.username, e.duration
        FROM executions e
        LEFT JOIN users u ON u.id = e.executed_by
        WHERE e.test_case_id = ?
        ORDER BY e.executed_at DESC
    """, (test_case_id,))
    return cur.fetchall()


# ---------- COMMENTS ----------
def add_comment(test_case_id, user_id, content):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO comments (test_case_id, user_id, content) VALUES (?, ?, ?)",
        (test_case_id, user_id, content)
    )
    conn.commit()


def get_comments(test_case_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT c.id, c.test_case_id, c.user_id, c.content, c.created_at, u.username
        FROM comments c
        LEFT JOIN users u ON u.id = c.user_id
        WHERE c.test_case_id = ?
        ORDER BY c.created_at
    """, (test_case_id,))
    return cur.fetchall()


# ---------- ATTACHMENTS ----------
def get_attachments(test_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT a.id, a.filename, u.username, a.created_at, a.filepath
            FROM attachments a
            LEFT JOIN users u ON u.id = a.user_id
            WHERE a.test_case_id = ?
            ORDER BY a.created_at DESC
        """, (test_id,))
        return cur.fetchall()
    except Exception:
        # filepath column missing - run migration then retry
        try:
            cur.execute("ALTER TABLE attachments ADD COLUMN filepath TEXT")
            conn.commit()
        except Exception:
            pass
        cur.execute("""
            SELECT a.id, a.filename, u.username, a.created_at, NULL as filepath
            FROM attachments a
            LEFT JOIN users u ON u.id = a.user_id
            WHERE a.test_case_id = ?
            ORDER BY a.created_at DESC
        """, (test_id,))
        return cur.fetchall()


def add_attachment(test_id, filename, user_id, filepath=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO attachments (test_case_id, filename, user_id, filepath) VALUES (?, ?, ?, ?)",
        (test_id, filename, user_id, filepath)
    )
    conn.commit()
    return cur.lastrowid


def remove_attachment(attachment_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM attachments WHERE id=?", (attachment_id,))
    conn.commit()


# ---------- TAGS ----------
def get_all_tags(project_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT DISTINCT tags FROM test_cases 
        WHERE project_id = ? AND tags IS NOT NULL AND tags != ''
    """, (project_id,))
        
    all_tags = set()
    for row in cur.fetchall():
        if row[0]:
            tags = [tag.strip() for tag in row[0].split(',')]
            all_tags.update(tags)
        
    return sorted(list(all_tags))


def add_tag_to_test_case(test_id, tag):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT tags FROM test_cases WHERE id=?", (test_id,))
    result = cur.fetchone()
        
    if result:
        current_tags = result[0] or ""
        existing_tags = [t.strip() for t in current_tags.split(',') if t.strip()]
            
        if tag not in existing_tags:
            existing_tags.append(tag)
            new_tags = ', '.join(existing_tags)
            cur.execute(
                "UPDATE test_cases SET tags=?, updated_at=? WHERE id=?",
                (new_tags, datetime.now().isoformat(), test_id)
            )
            conn.commit()
        
    return True


# ---------- TEST SUITES ----------
def get_test_suites(project_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT ts.id, ts.name, ts.description,
               (SELECT COUNT(*) FROM suite_members WHERE suite_id = ts.id) as test_count,
               ts.created_at
        FROM test_suites ts
        WHERE ts.project_id = ?
        ORDER BY ts.created_at DESC
    """, (project_id,))
    return cur.fetchall()


def create_test_suite(project_id, name, description, user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO test_suites (project_id, name, description, created_by) VALUES (?, ?, ?, ?)",
        (project_id, name, description, user_id)
    )
    suite_id = cur.lastrowid
        
    cur.execute(
        "INSERT INTO activity_log (project_id, user_id, action, details) VALUES (?, ?, ?, ?)",
        (project_id, user_id, "create_suite", f"Created test suite: {name}")
    )
        
    conn.commit()
    return suite_id


def delete_test_suite(suite_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM test_suites WHERE id=?", (suite_id,))
    conn.commit()


# ---------- ACTIVITY LOG ----------
def get_activity_log(project_id, limit=50):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT al.id, al.project_id, al.user_id, al.action, al.details, al.created_at, u.username
        FROM activity_log al
        LEFT JOIN users u ON u.id = al.user_id
        WHERE al.project_id = ?
        ORDER BY al.created_at DESC
        LIMIT ?
    """, (project_id, limit))
    return cur.fetchall()


# ---------- STATISTICS ----------
def get_project_statistics(project_id):
    conn = get_connection()
    cur = conn.cursor()
        
    # Total test cases
    cur.execute("SELECT COUNT(*) FROM test_cases WHERE project_id=?", (project_id,))
    total = cur.fetchone()[0]
        
    # By status
    cur.execute("""
        SELECT status, COUNT(*) FROM test_cases 
        WHERE project_id=? GROUP BY status
    """, (project_id,))
    by_status = dict(cur.fetchall())
        
    # By priority
    cur.execute("""
        SELECT priority, COUNT(*) FROM test_cases 
        WHERE project_id=? GROUP BY priority
    """, (project_id,))
    by_priority = dict(cur.fetchall())
        
    # Execution results
    cur.execute("""
        SELECT e.result, COUNT(*) FROM executions e
        JOIN test_cases tc ON tc.id = e.test_case_id
        WHERE tc.project_id=?
        GROUP BY e.result
    """, (project_id,))
    by_result = dict(cur.fetchall())
        
    return {
        'total': total,
        'by_status': by_status,
        'by_priority': by_priority,
        'by_result': by_result
    }