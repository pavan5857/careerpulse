import sqlite3
import json
from datetime import datetime

DB_PATH = 'careerpulse.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.executescript('''
            CREATE TABLE IF NOT EXISTS job_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                email TEXT,
                score REAL NOT NULL,
                skills TEXT NOT NULL,
                shortlisted INTEGER NOT NULL DEFAULT 0,
                processed_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (job_id) REFERENCES job_sessions(id)
            );
        ''')

def save_job(description):
    with get_db() as conn:
        cur = conn.execute('INSERT INTO job_sessions (description) VALUES (?)', (description,))
        return cur.lastrowid

def save_candidate(job_id, name, email, score, skills, shortlisted):
    with get_db() as conn:
        conn.execute(
            'INSERT INTO candidates (job_id, name, email, score, skills, shortlisted) VALUES (?,?,?,?,?,?)',
            (job_id, name, email or '', score, json.dumps(skills), int(shortlisted))
        )

def get_candidates_by_job(job_id):
    with get_db() as conn:
        rows = conn.execute(
            'SELECT * FROM candidates WHERE job_id=? ORDER BY score DESC', (job_id,)
        ).fetchall()
    return [dict(r) | {'skills': json.loads(r['skills'])} for r in rows]

def get_latest_job_id():
    with get_db() as conn:
        row = conn.execute('SELECT id FROM job_sessions ORDER BY id DESC LIMIT 1').fetchone()
    return row['id'] if row else None
