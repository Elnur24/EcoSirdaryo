import sqlite3
from datetime import datetime

DB_PATH = "eco_sirdaryo.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create Users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        coins INTEGER DEFAULT 0,
        referred_by INTEGER,
        created_at TEXT
    )
    """)
    
    # Create Uploads table (verifications)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS uploads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        trash_type TEXT,
        coins_earned INTEGER,
        status TEXT,
        file_id TEXT,
        created_at TEXT
    )
    """)
    
    # Create Orders table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        item_key TEXT,
        item_name TEXT,
        price INTEGER,
        status TEXT, -- 'pending', 'completed', 'cancelled'
        created_at TEXT
    )
    """)
    
    # Create Quiz Logs table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quiz_logs (
        user_id INTEGER,
        quiz_date TEXT,
        correct_answers INTEGER,
        score INTEGER,
        created_at TEXT,
        PRIMARY KEY (user_id, quiz_date)
    )
    """)
    
    conn.commit()
    conn.close()

def register_user(user_id, username, first_name, referred_by=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        # Check if referrer exists and is valid
        valid_referrer = None
        if referred_by and referred_by != user_id:
            cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (referred_by,))
            if cursor.fetchone():
                valid_referrer = referred_by
        
        now = datetime.now().isoformat()
        cursor.execute(
            "INSERT INTO users (user_id, username, first_name, coins, referred_by, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, username, first_name, 0, valid_referrer, now)
        )
        conn.commit()
        
        # Credit referrer with initial invitation notice (coins are credited after referral does their first verified action, or instantly)
        # Let's reward referral instantly with 50 coins to make it exciting!
        if valid_referrer:
            cursor.execute("UPDATE users SET coins = coins + 50 WHERE user_id = ?", (valid_referrer,))
            # Log the bonus
            cursor.execute(
                "INSERT INTO uploads (user_id, trash_type, coins_earned, status, file_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (valid_referrer, "referral_bonus", 50, "approved", "system", now)
            )
            conn.commit()
            
    conn.close()

def get_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def add_coins(user_id, amount):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def deduct_coins(user_id, amount):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET coins = coins - ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def log_upload(user_id, trash_type, coins_earned, file_id, status="approved"):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        "INSERT INTO uploads (user_id, trash_type, coins_earned, status, file_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, trash_type, coins_earned, status, file_id, now)
    )
    conn.commit()
    conn.close()

def get_user_stats(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT SUM(coins_earned) as total_earned, COUNT(id) as total_scans FROM uploads WHERE user_id = ? AND trash_type != 'referral_bonus'", (user_id,))
    row = cursor.fetchone()
    
    # Counts by category
    cursor.execute("SELECT trash_type, COUNT(id) as count FROM uploads WHERE user_id = ? GROUP BY trash_type", (user_id,))
    categories = {r['trash_type']: r['count'] for r in cursor.fetchall()}
    
    conn.close()
    return {
        "total_earned": row["total_earned"] or 0,
        "total_scans": row["total_scans"] or 0,
        "categories": categories
    }

def get_top_users(limit=10):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT user_id, username, first_name, coins FROM users ORDER BY coins DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_user_rank(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT count(*) + 1 as rank FROM users 
        WHERE coins > (SELECT coins FROM users WHERE user_id = ?)
    """, (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row["rank"] if row else 1

def create_order(user_id, item_key, item_name, price):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    # Deduct coins first
    cursor.execute("UPDATE users SET coins = coins - ? WHERE user_id = ?", (price, user_id))
    # Insert order
    cursor.execute(
        "INSERT INTO orders (user_id, item_key, item_name, price, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, item_key, item_name, price, "pending", now)
    )
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return order_id

def get_user_orders(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def check_quiz_taken(user_id, date_str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM quiz_logs WHERE user_id = ? AND quiz_date = ?", (user_id, date_str))
    row = cursor.fetchone()
    conn.close()
    return row is not None

def log_quiz(user_id, date_str, correct_answers, score):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute(
        "INSERT OR REPLACE INTO quiz_logs (user_id, quiz_date, correct_answers, score, created_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, date_str, correct_answers, score, now)
    )
    conn.commit()
    conn.close()

# Initialize Database on first import
init_db()
