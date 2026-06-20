import sqlite3
import json
from datetime import datetime

DB_NAME = "shortlister.db"


def init_db():
    """Create all database tables"""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Job postings table
    c.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Candidates table — one row per resume scored against a job
    c.execute('''
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER,
            name TEXT,
            filename TEXT,
            email TEXT,
            phone TEXT,
            final_score REAL,
            tfidf_score REAL,
            keyword_score REAL,
            verdict TEXT,
            years_experience INTEGER,
            matched_skills TEXT,
            missing_skills TEXT,
            resume_text TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (job_id) REFERENCES jobs (id)
        )
    ''')

    conn.commit()
    conn.close()


def save_job(title, description):
    """Save a job posting, return its id"""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute(
        "INSERT INTO jobs (title, description) VALUES (?, ?)",
        (title, description)
    )
    job_id = c.lastrowid
    conn.commit()
    conn.close()
    return job_id


def save_candidates(job_id, ranked_candidates):
    """
    Save a batch of scored candidates for a given job.
    ranked_candidates: output of matcher.rank_resumes()
    """
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    for cand in ranked_candidates:
        c.execute('''
            INSERT INTO candidates
            (job_id, name, filename, email, phone,
             final_score, tfidf_score, keyword_score,
             verdict, years_experience,
             matched_skills, missing_skills, resume_text)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            job_id,
            cand.get("name", "Unknown"),
            cand.get("filename", ""),
            cand.get("email", "Not found"),
            cand.get("phone", "Not found"),
            cand.get("final_score", 0),
            cand.get("tfidf_score", 0),
            cand.get("keyword_score", 0),
            cand.get("verdict", ""),
            cand.get("years_experience", 0),
            json.dumps(cand.get("matched_skills", [])),
            json.dumps(cand.get("missing_skills", [])),
            cand.get("text", "")
        ))

    conn.commit()
    conn.close()


def get_jobs():
    """Get all job postings, most recent first"""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute(
        "SELECT id, title, description, created_at "
        "FROM jobs ORDER BY created_at DESC"
    )
    rows = c.fetchall()
    conn.close()

    return [
        {
            "id": r[0],
            "title": r[1],
            "description": r[2],
            "created_at": r[3]
        }
        for r in rows
    ]


def get_candidates_for_job(job_id):
    """Get all scored candidates for a job, best score first"""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        SELECT name, filename, email, phone,
               final_score, tfidf_score, keyword_score,
               verdict, years_experience,
               matched_skills, missing_skills
        FROM candidates
        WHERE job_id = ?
        ORDER BY final_score DESC
    ''', (job_id,))
    rows = c.fetchall()
    conn.close()

    candidates = []
    for r in rows:
        candidates.append({
            "name": r[0],
            "filename": r[1],
            "email": r[2],
            "phone": r[3],
            "final_score": r[4],
            "tfidf_score": r[5],
            "keyword_score": r[6],
            "verdict": r[7],
            "years_experience": r[8],
            "matched_skills": json.loads(r[9]) if r[9] else [],
            "missing_skills": json.loads(r[10]) if r[10] else []
        })

    return candidates


def delete_job(job_id):
    """Delete a job and all its candidates"""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM candidates WHERE job_id = ?", (job_id,))
    c.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()