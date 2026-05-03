import warnings
warnings.filterwarnings('ignore', category=UserWarning, module='torchvision')

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import os
from datetime import datetime
from dotenv import load_dotenv
from functools import wraps
from mongo import (
    get_db, _ensure_indexes,
    save_job, get_job, get_jobs_by_recruiter, get_all_active_jobs,
    get_upcoming_jobs, get_recruiter_stats, update_job_status,
    save_candidate_result, get_candidates_by_job, get_applications_by_candidate,
    register_recruiter, login_recruiter,
    register_candidate, login_candidate,
    save_otp, verify_otp, reset_password as db_reset_password,
    get_recruiter
)
from resume_processor_simple import ResumeProcessor, SHORTLIST_THRESHOLD
from learning_path import LearningPathGenerator
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.secret_key = os.getenv('SECRET_KEY', 'careerpulse_secret')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# One processor per recruiter session — keyed by email
_processors = {}

def get_processor(email):
    if email not in _processors:
        _processors[email] = ResumeProcessor()
    return _processors[email]

learning_generator = LearningPathGenerator()

# Shared processor for candidate analysis — model loaded once at startup
_candidate_processor = ResumeProcessor()

SENDGRID_API_KEY    = os.getenv('SENDGRID_API_KEY')
SENDER_EMAIL        = os.getenv('SENDER_EMAIL', 'fromcareerpulse@gmail.com')
SENDER_NAME         = os.getenv('SENDER_NAME', 'CareerPulse Team')
RECRUITER_EMAIL     = os.getenv('RECRUITER_EMAIL', '')
RECRUITER_PASSWORD  = os.getenv('RECRUITER_PASSWORD', '')

@app.before_request
def setup_db_once():
    app.before_request_funcs[None].remove(setup_db_once)
    _ensure_indexes()

# ── Auth decorators ───────────────────────────────────────────
def recruiter_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'recruiter':
            return redirect(url_for('recruiter_login'))
        return f(*args, **kwargs)
    return decorated

def candidate_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'candidate':
            return redirect(url_for('candidate_login'))
        return f(*args, **kwargs)
    return decorated

# ── Email ─────────────────────────────────────────────────────
def send_email(candidate_name, candidate_email, score_pct, rank, total,
               shortlisted, job_title='', company=''):
    if not SENDGRID_API_KEY or not candidate_email:
        return
    try:
        if shortlisted:
            subject      = '🎉 You have been Shortlisted! — CareerPulse'
            banner_bg    = 'linear-gradient(135deg,#059669,#10b981)'
            banner_icon  = '🎉'
            banner_title = 'Congratulations! You are Shortlisted!'
            banner_sub   = 'Your resume stood out and you have been selected for the next round.'
            score_color  = '#a78bfa'
            body_msg     = (f'We are excited to inform you that your resume has been reviewed and you have been '
                            f'<strong style="color:#6ee7b7;">shortlisted</strong> for <strong>{job_title}</strong> '
                            f'at <strong>{company}</strong>! Our recruitment team will be in touch shortly.')
            tip = '💡 <strong>Tip:</strong> Keep polishing your skills using the learning path on your CareerPulse dashboard.'
        else:
            subject      = '📌 Application Update — CareerPulse'
            banner_bg    = 'linear-gradient(135deg,#7c3aed,#2563eb)'
            banner_icon  = '📌'
            banner_title = 'Thank You for Applying'
            banner_sub   = 'We appreciate the time you took to apply.'
            score_color  = '#f87171'
            body_msg     = (f'After carefully reviewing your resume for <strong>{job_title}</strong> at '
                            f'<strong>{company}</strong>, we regret to inform you that you have '
                            f'<strong style="color:#fca5a5;">not been shortlisted</strong> at this time. '
                            f'Your score of <strong>{score_pct}%</strong> did not meet our current threshold.')
            tip = '📚 <strong>Next Step:</strong> Visit your CareerPulse dashboard to see your personalized learning path.'

        html = f"""
        <div style="font-family:'Segoe UI',sans-serif;max-width:600px;margin:0 auto;background:#0f0c29;color:#fff;border-radius:16px;overflow:hidden;">
            <div style="background:{banner_bg};padding:36px 32px;text-align:center;">
                <div style="font-size:2.5rem;margin-bottom:10px;">{banner_icon}</div>
                <h1 style="margin:0;font-size:1.6rem;font-weight:900;">{banner_title}</h1>
                <p style="margin:10px 0 0;opacity:0.85;font-size:0.95rem;">{banner_sub}</p>
            </div>
            <div style="padding:32px;">
                <p style="font-size:1rem;margin-bottom:16px;">Hi <strong>{candidate_name}</strong>,</p>
                <p style="color:rgba(255,255,255,0.75);line-height:1.7;margin-bottom:24px;">{body_msg}</p>
                <div style="display:flex;gap:12px;margin-bottom:28px;flex-wrap:wrap;">
                    <div style="flex:1;min-width:130px;background:rgba(124,58,237,0.2);border:1px solid rgba(124,58,237,0.4);border-radius:12px;padding:16px;text-align:center;">
                        <div style="font-size:1.8rem;font-weight:900;color:{score_color};">{score_pct}%</div>
                        <div style="font-size:0.72rem;color:rgba(255,255,255,0.5);margin-top:4px;">Match Score</div>
                    </div>
                    <div style="flex:1;min-width:130px;background:rgba(37,99,235,0.2);border:1px solid rgba(37,99,235,0.4);border-radius:12px;padding:16px;text-align:center;">
                        <div style="font-size:1.8rem;font-weight:900;color:#60a5fa;">#{rank}</div>
                        <div style="font-size:0.72rem;color:rgba(255,255,255,0.5);margin-top:4px;">Your Rank</div>
                    </div>
                    <div style="flex:1;min-width:130px;background:rgba(16,185,129,0.15);border:1px solid rgba(16,185,129,0.3);border-radius:12px;padding:16px;text-align:center;">
                        <div style="font-size:1.8rem;font-weight:900;color:#6ee7b7;">{total}</div>
                        <div style="font-size:0.72rem;color:rgba(255,255,255,0.5);margin-top:4px;">Total Candidates</div>
                    </div>
                </div>
                <div style="background:rgba(255,255,255,0.05);border:1px solid rgba(255,255,255,0.1);border-radius:12px;padding:16px;margin-bottom:24px;">
                    <p style="margin:0;font-size:0.85rem;color:rgba(255,255,255,0.55);">{tip}</p>
                </div>
                <p style="color:rgba(255,255,255,0.35);font-size:0.8rem;margin:0;">Best regards,<br>
                <strong style="color:#a78bfa;">{SENDER_NAME}</strong></p>
            </div>
        </div>"""
        message = Mail(from_email=(SENDER_EMAIL, SENDER_NAME),
                       to_emails=candidate_email, subject=subject, html_content=html)
        SendGridAPIClient(SENDGRID_API_KEY).send(message)
    except Exception as e:
        print(f'Email error: {type(e).__name__}: {e}')

# ── Home ──────────────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

# ═══════════════════════════════════════════════════════════════
# RECRUITER AUTH
# ═══════════════════════════════════════════════════════════════
@app.route('/recruiter/login', methods=['GET', 'POST'])
def recruiter_login():
    if session.get('role') == 'recruiter':
        return redirect(url_for('recruiter_dashboard'))
    error = None
    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        rec = None
        try:
            rec, _ = login_recruiter(email, password)
        except Exception:
            # fallback to env admin
            if email == RECRUITER_EMAIL and password == RECRUITER_PASSWORD:
                rec = {'name': 'Admin', 'company': 'CareerPulse', 'email': email}
        if rec:
            session.clear()
            session['role']    = 'recruiter'
            session['email']   = email
            session['name']    = rec.get('name', 'Recruiter')
            session['company'] = rec.get('company', '')
            return redirect(url_for('recruiter_dashboard'))
        error = 'Invalid email or password'
    return render_template('recruiter_login.html', error=error)

@app.route('/recruiter/register', methods=['GET', 'POST'])
def recruiter_register():
    if session.get('role') == 'recruiter':
        return redirect(url_for('recruiter_dashboard'))
    error = None
    if request.method == 'POST':
        name     = request.form.get('name', '').strip()
        company  = request.form.get('company', '').strip()
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        if not all([name, company, email, password]):
            error = 'All fields are required'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters'
        else:
            # check duplicate before sending OTP
            from mongo import get_db as _gdb
            if _gdb().recruiters.find_one({'email': email}):
                error = 'Email already registered'
            else:
                otp = save_otp(email, 'recruiter_reg')
                _send_otp_email(email, otp, 'recruiter', subject='✉️ Verify your CareerPulse email', heading='Verify Your Email', body='Use this OTP to verify your email and complete registration.')
                session['pending_reg'] = {'name': name, 'company': company, 'email': email, 'password': password, 'role': 'recruiter'}
                return redirect(url_for('verify_email', role='recruiter'))
    return render_template('recruiter_register.html', error=error)

@app.route('/recruiter/logout')
def recruiter_logout():
    email = session.get('email')
    session.clear()
    # clean up in-memory processor for this recruiter
    if email and email in _processors:
        del _processors[email]
    return redirect(url_for('recruiter_login'))

# ═══════════════════════════════════════════════════════════════
# CANDIDATE AUTH
# ═══════════════════════════════════════════════════════════════
@app.route('/candidate/login', methods=['GET', 'POST'])
def candidate_login():
    if session.get('role') == 'candidate':
        return redirect(url_for('candidate_dashboard'))
    error = None
    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        cand = None
        try:
            cand, _ = login_candidate(email, password)
        except Exception:
            pass
        if cand:
            session.clear()
            session['role']  = 'candidate'
            session['name']  = cand.get('name', '')
            session['email'] = email
            return redirect(url_for('candidate_dashboard'))
        error = 'Invalid email or password'
    return render_template('candidate_login.html', error=error)

@app.route('/candidate/register', methods=['GET', 'POST'])
def candidate_register():
    if session.get('role') == 'candidate':
        return redirect(url_for('candidate_dashboard'))
    error = None
    if request.method == 'POST':
        name     = request.form.get('name', '').strip()
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        if not all([name, email, password]):
            error = 'All fields are required'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters'
        else:
            from mongo import get_db as _gdb
            if _gdb().candidates_auth.find_one({'email': email}):
                error = 'Email already registered'
            else:
                otp = save_otp(email, 'candidate_reg')
                _send_otp_email(email, otp, 'candidate', subject='✉️ Verify your CareerPulse email', heading='Verify Your Email', body='Use this OTP to verify your email and complete registration.')
                session['pending_reg'] = {'name': name, 'email': email, 'password': password, 'role': 'candidate'}
                return redirect(url_for('verify_email', role='candidate'))
    return render_template('candidate_register.html', error=error)

@app.route('/candidate/logout')
def candidate_logout():
    session.clear()
    return redirect(url_for('candidate_login'))

# ═══════════════════════════════════════════════════════════════
# FORGOT / RESET PASSWORD  (shared for recruiter & candidate)
# ═══════════════════════════════════════════════════════════════
def _send_otp_email(email, otp, role, subject=None, heading=None, body=None):
    if not SENDGRID_API_KEY:
        return
    role_label = 'Recruiter' if role in ('recruiter', 'recruiter_reg') else 'Candidate'
    subject  = subject  or '🔐 Your CareerPulse Password Reset OTP'
    heading  = heading  or 'Password Reset OTP'
    body     = body     or f'Use the OTP below to reset your CareerPulse password. It expires in <strong>10 minutes</strong>.'
    html = f"""
    <div style="font-family:'Segoe UI',sans-serif;max-width:480px;margin:0 auto;background:#0f0c29;color:#fff;border-radius:16px;overflow:hidden;">
        <div style="background:linear-gradient(135deg,#7c3aed,#2563eb);padding:32px;text-align:center;">
            <div style="font-size:2rem;">✉️</div>
            <h1 style="margin:10px 0 0;font-size:1.4rem;">{heading}</h1>
        </div>
        <div style="padding:32px;">
            <p>Hi <strong>{role_label}</strong>,</p>
            <p style="color:rgba(255,255,255,0.7);margin:12px 0;">{body}</p>
            <div style="background:rgba(124,58,237,0.2);border:1px solid rgba(124,58,237,0.4);border-radius:12px;padding:20px;text-align:center;margin:20px 0;">
                <div style="font-size:2.4rem;font-weight:900;letter-spacing:10px;color:#a78bfa;">{otp}</div>
            </div>
            <p style="color:rgba(255,255,255,0.4);font-size:0.8rem;">If you did not request this, please ignore this email.</p>
        </div>
    </div>"""
    try:
        from sendgrid.helpers.mail import Mail
        message = Mail(from_email=(SENDER_EMAIL, SENDER_NAME),
                       to_emails=email, subject=subject, html_content=html)
        SendGridAPIClient(SENDGRID_API_KEY).send(message)
    except Exception as e:
        print(f'OTP email error: {e}')

@app.route('/<role>/forgot-password', methods=['GET', 'POST'])
def forgot_password(role):
    if role not in ('recruiter', 'candidate'):
        return redirect(url_for('index'))
    error, success = None, None
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        # check user exists
        db = get_db()
        collection = 'recruiters' if role == 'recruiter' else 'candidates_auth'
        user = db[collection].find_one({'email': email})
        if not user:
            error = 'No account found with that email address'
        else:
            otp = save_otp(email, role)
            _send_otp_email(email, otp, role)
            session['reset_email'] = email
            session['reset_role']  = role
            return redirect(url_for('reset_password_page', role=role))
    return render_template('forgot_password.html', role=role, error=error, success=success)

@app.route('/<role>/reset-password', methods=['GET', 'POST'])
def reset_password_page(role):
    if role not in ('recruiter', 'candidate'):
        return redirect(url_for('index'))
    email = session.get('reset_email')
    if not email or session.get('reset_role') != role:
        return redirect(url_for('forgot_password', role=role))
    error = None
    if request.method == 'POST':
        otp          = request.form.get('otp', '').strip()
        new_password = request.form.get('new_password', '').strip()
        confirm      = request.form.get('confirm_password', '').strip()
        if len(new_password) < 6:
            error = 'Password must be at least 6 characters'
        elif new_password != confirm:
            error = 'Passwords do not match'
        elif not verify_otp(email, role, otp):
            error = 'Invalid or expired OTP'
        else:
            db_reset_password(email, role, new_password)
            session.pop('reset_email', None)
            session.pop('reset_role', None)
            login_url = url_for('recruiter_login') if role == 'recruiter' else url_for('candidate_login')
            return redirect(login_url + '?reset=1')
    return render_template('reset_password.html', role=role, email=email, error=error)

@app.route('/<role>/verify-email', methods=['GET', 'POST'])
def verify_email(role):
    if role not in ('recruiter', 'candidate'):
        return redirect(url_for('index'))
    pending = session.get('pending_reg')
    if not pending or pending.get('role') != role:
        return redirect(url_for('recruiter_register' if role == 'recruiter' else 'candidate_register'))
    email = pending['email']
    error = None
    if request.method == 'POST':
        otp = request.form.get('otp', '').strip()
        otp_role = role + '_reg'
        if not verify_otp(email, otp_role, otp):
            error = 'Invalid or expired OTP'
        else:
            try:
                if role == 'recruiter':
                    ok, err = register_recruiter(pending['name'], pending['company'], email, pending['password'])
                else:
                    ok, err = register_candidate(pending['name'], email, pending['password'])
                if not ok:
                    error = err
                else:
                    session.pop('pending_reg', None)
                    login_url = url_for('recruiter_login') if role == 'recruiter' else url_for('candidate_login')
                    return redirect(login_url + '?verified=1')
            except Exception as e:
                error = f'Registration failed — {str(e)}'
    return render_template('verify_email.html', role=role, email=email, error=error)

@app.route('/<role>/register/resend-otp')
def resend_registration_otp(role):
    if role not in ('recruiter', 'candidate'):
        return redirect(url_for('index'))
    pending = session.get('pending_reg')
    if not pending or pending.get('role') != role:
        return redirect(url_for('recruiter_register' if role == 'recruiter' else 'candidate_register'))
    otp = save_otp(pending['email'], role + '_reg')
    _send_otp_email(pending['email'], otp, role, subject='✉️ Verify your CareerPulse email',
                    heading='Verify Your Email', body='Use this OTP to verify your email and complete registration.')
    return redirect(url_for('verify_email', role=role))

# ═══════════════════════════════════════════════════════════════
# RECRUITER DASHBOARD  (fully isolated by session email)
# ═══════════════════════════════════════════════════════════════
@app.route('/recruiter')
@recruiter_required
def recruiter_dashboard():
    email = session['email']
    try:
        jobs = get_jobs_by_recruiter(email)
    except Exception:
        jobs = []
    try:
        upcoming = get_upcoming_jobs(email)
    except Exception:
        upcoming = []
    try:
        stats = get_recruiter_stats(email)
    except Exception:
        stats = {'total_jobs': 0, 'active_jobs': 0, 'upcoming_jobs': 0,
                 'total_candidates': 0, 'shortlisted': 0}

    # attach per-job candidate counts
    db = None
    try:
        db = get_db()
    except Exception:
        pass
    for job in jobs:
        try:
            job['candidate_count']   = db.applications.count_documents({'job_id': job['_id']})
            job['shortlisted_count'] = db.applications.count_documents({'job_id': job['_id'], 'shortlisted': True})
        except Exception:
            job['candidate_count']   = 0
            job['shortlisted_count'] = 0

    return render_template('recruiter.html',
        recruiter_name  = session.get('name'),
        recruiter_email = email,
        company         = session.get('company', ''),
        jobs            = jobs,
        upcoming        = upcoming,
        stats           = stats,
        threshold       = int(SHORTLIST_THRESHOLD * 100))

# ── Post Job ──────────────────────────────────────────────────
@app.route('/post_job', methods=['GET', 'POST'])
@recruiter_required
def post_job():
    if request.method == 'POST':
        email        = session['email']
        title        = request.form.get('title', '').strip()
        company      = request.form.get('company', session.get('company', '')).strip()
        location     = request.form.get('location', '').strip()
        job_type     = request.form.get('job_type', '').strip()
        experience   = request.form.get('experience', '').strip()
        salary       = request.form.get('salary', '').strip()
        description  = request.form.get('description', '').strip()
        scheduled_at = request.form.get('scheduled_at', '').strip() or None
        is_ajax      = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

        if not title or not description:
            if is_ajax:
                return jsonify({'error': 'Title and description are required'}), 400
            return render_template('post_job.html',
                                   error='Title and description are required',
                                   company=session.get('company', ''))

        sched_dt = None
        if scheduled_at:
            try:
                sched_dt = datetime.fromisoformat(scheduled_at)
            except Exception:
                pass

        # extract sample resume texts (scoped to this recruiter's processor)
        processor    = get_processor(email)
        sample_texts = []
        for f in request.files.getlist('sample_resumes'):
            if f.filename:
                fpath = os.path.join(app.config['UPLOAD_FOLDER'], f.filename)
                f.save(fpath)
                try:
                    if f.filename.endswith('.pdf'):
                        sample_texts.append(processor.extract_text_from_pdf(fpath))
                    elif f.filename.endswith('.docx'):
                        sample_texts.append(processor.extract_text_from_docx(fpath))
                except Exception:
                    pass

        job_id = None
        try:
            job_id = save_job(title, description, email, company, location,
                              job_type, experience, salary, sample_texts, sched_dt)
        except Exception as e:
            print(f'DB save_job failed: {e}')
            if is_ajax:
                return jsonify({'error': 'Database error saving job'}), 500

        # store in session so upload_resumes can use it immediately
        session['job_id']               = job_id
        session['job_description']      = description
        session['sample_resume_texts']  = sample_texts

        if is_ajax:
            return jsonify({'status': 'success', 'job_id': job_id or ''})
        return redirect(url_for('recruiter_dashboard'))

    return render_template('post_job.html', company=session.get('company', ''))

# ── Upload Resumes (batch, tied to current job in session) ────
@app.route('/upload_resumes', methods=['POST'])
@recruiter_required
def upload_resumes():
    email    = session['email']
    job_id   = session.get('job_id', '')
    job_desc = session.get('job_description', '')

    if not job_desc:
        return jsonify({'error': 'Please post a job first before uploading resumes'})

    processor    = get_processor(email)
    sample_texts = session.get('sample_resume_texts', [])
    results, errors = [], []

    for file in request.files.getlist('resumes'):
        if not file.filename:
            continue
        try:
            fpath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
            file.save(fpath)
            candidate_name = os.path.splitext(file.filename)[0]
            candidate = processor.process_resume(
                fpath, job_desc, candidate_name,
                sample_resume_texts=sample_texts
            )
            results.append(candidate)
            if job_id:
                try:
                    save_candidate_result(
                        job_id, candidate['name'], candidate.get('email', ''),
                        candidate['score'], candidate['skills'],
                        candidate['score'] >= SHORTLIST_THRESHOLD, [], []
                    )
                except Exception as e:
                    print(f'save_candidate_result failed: {e}')
        except Exception as e:
            errors.append(f'{file.filename}: {str(e)}')

    resp = {'status': 'success', 'processed': len(results)}
    if errors:
        resp['warnings'] = errors
    return jsonify(resp)

# ── Job status toggle ─────────────────────────────────────────
@app.route('/job/<job_id>/status', methods=['POST'])
@recruiter_required
def toggle_job_status(job_id):
    # verify this job belongs to the logged-in recruiter
    job = get_job(job_id)
    if not job or job.get('recruiter_email') != session['email']:
        return jsonify({'error': 'Not authorised'}), 403
    status = request.json.get('status', 'active')
    try:
        update_job_status(job_id, status)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ── Job candidates API ────────────────────────────────────────
@app.route('/job/<job_id>/candidates')
@recruiter_required
def job_candidates(job_id):
    # verify ownership
    job = get_job(job_id)
    if not job or job.get('recruiter_email') != session['email']:
        return jsonify({'error': 'Not authorised'}), 403
    try:
        candidates = get_candidates_by_job(job_id)
        threshold  = SHORTLIST_THRESHOLD
        for c in candidates:
            c['shortlisted'] = c.get('score', 0) >= threshold
        return jsonify(candidates)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ═══════════════════════════════════════════════════════════════
# CANDIDATE DASHBOARD  (fully isolated by session email)
# ═══════════════════════════════════════════════════════════════
@app.route('/candidate')
@candidate_required
def candidate_dashboard():
    email = session['email']
    try:
        applications = get_applications_by_candidate(email)
    except Exception:
        applications = []
    try:
        active_jobs = get_all_active_jobs()
    except Exception:
        active_jobs = []
    return render_template('candidate.html',
        candidate_name  = session.get('name'),
        candidate_email = email,
        applications    = applications,
        active_jobs     = active_jobs)

# ── Candidate Analysis ────────────────────────────────────────
@app.route('/candidate_analysis', methods=['POST'])
@candidate_required
def candidate_analysis():
    email        = session['email']
    job_id       = request.form.get('job_id', '').strip()
    job_desc     = ''
    sample_texts = []
    company      = ''
    job_title    = ''

    if job_id:
        try:
            job = get_job(job_id)
            if job:
                job_desc     = job.get('description', '')
                sample_texts = job.get('sample_resume_texts', [])
                company      = job.get('company', '')
                job_title    = job.get('title', '')
        except Exception:
            pass

    if not job_desc:
        return jsonify({'error': 'No job description found. Please select a valid job.'})

    file = request.files.get('resume')
    if not file or not file.filename:
        return jsonify({'error': 'No resume file uploaded'})

    try:
        fpath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(fpath)

        candidate_name  = session.get('name') or os.path.splitext(file.filename)[0]
        candidate_email = email

        processor = _candidate_processor
        candidate = processor.process_resume(
            fpath, job_desc, candidate_name, candidate_email,
            sample_resume_texts=sample_texts
        )

        # rank against all candidates for this job from DB
        all_in_job = get_candidates_by_job(job_id) if job_id else []
        scores     = sorted([c.get('score', 0) for c in all_in_job], reverse=True)
        score      = candidate['score']
        rank       = next((i + 1 for i, s in enumerate(scores) if s <= score), len(scores) + 1)
        total      = len(scores) + 1  # include current candidate

        missing_skills = processor.get_missing_skills(candidate['skills'], job_desc)
        prioritized    = learning_generator.get_skill_priority(missing_skills, job_desc)
        learning_path  = learning_generator.generate_learning_path(prioritized)
        score_pct      = round(score * 100, 2)
        shortlisted    = score >= SHORTLIST_THRESHOLD

        send_email(candidate_name, candidate_email, score_pct, rank,
                   total, shortlisted, job_title, company)

        if job_id:
            try:
                save_candidate_result(job_id, candidate_name, candidate_email,
                                      score, candidate['skills'], shortlisted,
                                      missing_skills, learning_path)
            except Exception as e:
                print(f'save_candidate_result failed: {e}')

        return jsonify({
            'match_percentage':  score_pct,
            'shortlisted':       shortlisted,
            'threshold':         int(SHORTLIST_THRESHOLD * 100),
            'rank':              rank,
            'total_candidates':  total,
            'current_skills':    candidate['skills'],
            'missing_skills':    missing_skills,
            'learning_path':     learning_path,
            'candidate_name':    candidate_name,
            'candidate_email':   candidate_email,
            'job_title':         job_title,
            'company':           company
        })
    except Exception as e:
        return jsonify({'error': f'Error processing resume: {str(e)}'})

# ── Test Resume (no DB save, no email) ──────────────────────
@app.route('/test_resume', methods=['POST'])
@candidate_required
def test_resume():
    job_desc = request.form.get('job_description', '').strip()
    if not job_desc:
        return jsonify({'error': 'Please provide a job description'})

    file = request.files.get('resume')
    if not file or not file.filename:
        return jsonify({'error': 'No resume file uploaded'})

    try:
        fpath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(fpath)

        processor = _candidate_processor
        candidate = processor.process_resume(fpath, job_desc, session.get('name', 'Candidate'))

        missing_skills = processor.get_missing_skills(candidate['skills'], job_desc)
        prioritized    = learning_generator.get_skill_priority(missing_skills, job_desc)
        learning_path  = learning_generator.generate_learning_path(prioritized)

        return jsonify({
            'match_percentage': round(candidate['score'] * 100, 2),
            'current_skills':   candidate['skills'],
            'missing_skills':   missing_skills,
            'learning_path':    learning_path,
        })
    except Exception as e:
        return jsonify({'error': f'Error processing resume: {str(e)}'})


if __name__ == '__main__':
    port = int(os.getenv('PORT', 7860))
    app.run(host='0.0.0.0', port=port, debug=False)
