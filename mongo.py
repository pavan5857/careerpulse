from pymongo import MongoClient, ASCENDING, DESCENDING
from datetime import datetime, timedelta
from bson import ObjectId
import hashlib, os, random
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv()

_client = None

def get_db():
    global _client
    if _client is None:
        mongo_uri = os.getenv('MONGO_URI', '').strip()
        if not mongo_uri:
            user   = quote_plus(os.getenv('MONGO_USER', '').strip())
            pwd    = quote_plus(os.getenv('MONGO_PASS', '').strip())
            host   = os.getenv('MONGO_HOST', 'localhost').strip()
            dbname = os.getenv('MONGO_DBNAME', 'careerpulse').strip()
            mongo_uri = f'mongodb+srv://{user}:{pwd}@{host}/{dbname}?retryWrites=true&w=majority&appName=Cluster0'
        _client = MongoClient(
            mongo_uri,
            serverSelectionTimeoutMS=10000,
            connectTimeoutMS=10000,
            socketTimeoutMS=10000,
            maxPoolSize=10
        )
    return _client[os.getenv('MONGO_DBNAME', 'careerpulse')]

def _ensure_indexes():
    try:
        db = get_db()
        db.recruiters.create_index('email', unique=True)
        db.candidates_auth.create_index('email', unique=True)
        db.job_postings.create_index([('recruiter_email', ASCENDING), ('created_at', DESCENDING)])
        db.job_postings.create_index('status')
        db.applications.create_index([('job_id', ASCENDING), ('score', DESCENDING)])
        db.applications.create_index('email')
    except Exception as e:
        print(f'Index creation skipped: {e}')

def _hash(p):
    return hashlib.sha256(p.encode()).hexdigest()

def _s(doc):
    if doc is None:
        return None
    d = dict(doc)
    d['_id'] = str(d['_id'])
    for k in ('created_at', 'scheduled_at', 'processed_at'):
        if k in d and isinstance(d[k], datetime):
            d[k] = d[k].isoformat()
    return d

# ── Recruiters ────────────────────────────────────────────────
def register_recruiter(name, company, email, password):
    db = get_db()
    if db.recruiters.find_one({'email': email}):
        return None, 'Email already registered'
    db.recruiters.insert_one({
        'name': name, 'company': company, 'email': email,
        'password': _hash(password), 'created_at': datetime.utcnow()
    })
    return True, None

def login_recruiter(email, password):
    rec = get_db().recruiters.find_one({'email': email})
    if rec and rec['password'] == _hash(password):
        return rec, None
    return None, 'Invalid email or password'

def upsert_recruiter(email, password, name='Recruiter', company='CareerPulse'):
    get_db().recruiters.update_one(
        {'email': email},
        {'$setOnInsert': {
            'name': name, 'company': company, 'email': email,
            'password': _hash(password), 'created_at': datetime.utcnow()
        }},
        upsert=True
    )

def get_recruiter(email):
    return get_db().recruiters.find_one({'email': email})

# ── Password Reset (shared for both roles) ────────────────────
def save_otp(email, role):
    otp = str(random.randint(100000, 999999))
    get_db().password_resets.replace_one(
        {'email': email, 'role': role},
        {'email': email, 'role': role, 'otp': _hash(otp),
         'expires_at': datetime.utcnow() + timedelta(minutes=10)},
        upsert=True
    )
    return otp

def verify_otp(email, role, otp):
    rec = get_db().password_resets.find_one({'email': email, 'role': role})
    if not rec:
        return False
    if rec['expires_at'] < datetime.utcnow():
        return False
    return rec['otp'] == _hash(otp)

def reset_password(email, role, new_password):
    collection = 'recruiters' if role == 'recruiter' else 'candidates_auth'
    get_db()[collection].update_one(
        {'email': email},
        {'$set': {'password': _hash(new_password)}}
    )
    get_db().password_resets.delete_one({'email': email, 'role': role})

# ── Candidates ────────────────────────────────────────────────
def register_candidate(name, email, password):
    db = get_db()
    if db.candidates_auth.find_one({'email': email}):
        return None, 'Email already registered'
    db.candidates_auth.insert_one({
        'name': name, 'email': email,
        'password': _hash(password), 'created_at': datetime.utcnow()
    })
    return True, None

def login_candidate(email, password):
    cand = get_db().candidates_auth.find_one({'email': email})
    if cand and cand['password'] == _hash(password):
        return cand, None
    return None, 'Invalid email or password'

# ── Job Postings ──────────────────────────────────────────────
def save_job(title, description, recruiter_email, company='', location='',
             job_type='', experience='', salary='',
             sample_resume_texts=None, scheduled_at=None):
    result = get_db().job_postings.insert_one({
        'title': title,
        'description': description,
        'recruiter_email': recruiter_email,
        'company': company,
        'location': location,
        'job_type': job_type,
        'experience': experience,
        'salary': salary,
        'sample_resume_texts': sample_resume_texts or [],
        'status': 'upcoming' if scheduled_at else 'active',
        'scheduled_at': scheduled_at,
        'created_at': datetime.utcnow()
    })
    return str(result.inserted_id)

def get_job(job_id):
    try:
        return _s(get_db().job_postings.find_one({'_id': ObjectId(job_id)}))
    except Exception:
        return None

def get_jobs_by_recruiter(recruiter_email):
    jobs = get_db().job_postings.find(
        {'recruiter_email': recruiter_email}
    ).sort('created_at', DESCENDING)
    return [_s(j) for j in jobs]

def get_all_active_jobs():
    jobs = get_db().job_postings.find(
        {'status': 'active'},
        {'sample_resume_texts': 0}
    ).sort('created_at', DESCENDING)
    return [_s(j) for j in jobs]

def get_upcoming_jobs(recruiter_email):
    jobs = get_db().job_postings.find(
        {'recruiter_email': recruiter_email, 'status': 'upcoming'},
        {'sample_resume_texts': 0}
    ).sort('scheduled_at', ASCENDING)
    return [_s(j) for j in jobs]

def update_job_status(job_id, status):
    get_db().job_postings.update_one(
        {'_id': ObjectId(job_id)},
        {'$set': {'status': status, 'updated_at': datetime.utcnow()}}
    )

def get_recruiter_stats(recruiter_email):
    db = get_db()
    job_ids = [str(j['_id']) for j in db.job_postings.find(
        {'recruiter_email': recruiter_email}, {'_id': 1}
    )]
    return {
        'total_jobs':       len(job_ids),
        'active_jobs':      db.job_postings.count_documents({'recruiter_email': recruiter_email, 'status': 'active'}),
        'upcoming_jobs':    db.job_postings.count_documents({'recruiter_email': recruiter_email, 'status': 'upcoming'}),
        'total_candidates': db.applications.count_documents({'job_id': {'$in': job_ids}}),
        'shortlisted':      db.applications.count_documents({'job_id': {'$in': job_ids}, 'shortlisted': True}),
    }

# ── Applications ──────────────────────────────────────────────
def save_candidate_result(job_id, name, email, score, skills,
                          shortlisted, missing_skills, learning_path):
    get_db().applications.insert_one({
        'job_id':         job_id,
        'name':           name,
        'email':          email or '',
        'score':          score,
        'skills':         skills,
        'shortlisted':    shortlisted,
        'missing_skills': missing_skills,
        'learning_path':  learning_path,
        'status':         'shortlisted' if shortlisted else 'rejected',
        'processed_at':   datetime.utcnow()
    })

def get_candidates_by_job(job_id):
    rows = get_db().applications.find(
        {'job_id': job_id}, {'_id': 0}
    ).sort('score', DESCENDING)
    return list(rows)

def get_applications_by_candidate(email):
    rows = get_db().applications.find(
        {'email': email}, {'_id': 0}
    ).sort('processed_at', DESCENDING)
    results = []
    for r in rows:
        job = get_job(r['job_id']) if r.get('job_id') else None
        r['job_title']    = job.get('title', 'Untitled Job') if job else 'Unknown Job'
        r['job_company']  = job.get('company', '')           if job else ''
        r['job_location'] = job.get('location', '')          if job else ''
        results.append(r)
    return results
