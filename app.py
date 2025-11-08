from flask import Flask, render_template, redirect, url_for, request, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from werkzeug.middleware.proxy_fix import ProxyFix
from authlib.integrations.flask_client import OAuth
from datetime import datetime
from functools import wraps
import os
from PIL import Image

app = Flask(__name__)
app.secret_key = os.environ.get('SESSION_SECRET')
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
app.config['SECRET_KEY'] = os.environ.get('SESSION_SECRET', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///studentsmart.db')
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
app.config['GOOGLE_CLIENT_ID'] = os.environ.get('GOOGLE_OAUTH_CLIENT_ID')
app.config['GOOGLE_CLIENT_SECRET'] = os.environ.get('GOOGLE_OAUTH_CLIENT_SECRET')
app.config['WTF_CSRF_ENABLED'] = True

db = SQLAlchemy(app)
migrate = Migrate(app, db)
login_manager = LoginManager(app)
login_manager.login_view = 'index'
csrf = CSRFProtect(app)
oauth = OAuth(app)

google = oauth.register(
    name='google',
    client_id=app.config['GOOGLE_CLIENT_ID'],
    client_secret=app.config['GOOGLE_CLIENT_SECRET'],
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

def generate_slug(name):
    import re
    slug = name.lower().strip()
    slug = re.sub(r'[^\w\s-]', '', slug)
    slug = re.sub(r'[-\s]+', '-', slug)
    return slug

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    name = db.Column(db.String(150))
    slug = db.Column(db.String(200), unique=True)
    role = db.Column(db.String(20), default='student')
    password_hash = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)
    profile_completed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    profile = db.relationship('Profile', backref='user', uselist=False, cascade='all, delete-orphan')
    applications = db.relationship('Application', backref='applicant', lazy=True, cascade='all, delete-orphan')

class Profile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    phone = db.Column(db.String(20))
    college = db.Column(db.String(200))
    state = db.Column(db.String(100))
    city = db.Column(db.String(100))
    bio = db.Column(db.Text)
    profile_photo = db.Column(db.String(200))
    resume = db.Column(db.String(200))
    linkedin_url = db.Column(db.String(200))
    github_url = db.Column(db.String(200))
    portfolio_url = db.Column(db.String(200))
    availability = db.Column(db.String(50))
    status = db.Column(db.String(20), default='pending')
    featured = db.Column(db.Boolean, default=False)
    educations = db.relationship('Education', backref='profile', lazy=True, cascade='all, delete-orphan')
    experiences = db.relationship('WorkExperience', backref='profile', lazy=True, cascade='all, delete-orphan')
    skills = db.relationship('Skill', backref='profile', lazy=True, cascade='all, delete-orphan')
    certifications = db.relationship('Certification', backref='profile', lazy=True, cascade='all, delete-orphan')

class Education(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    profile_id = db.Column(db.Integer, db.ForeignKey('profile.id'), nullable=False)
    institution = db.Column(db.String(200), nullable=False)
    degree = db.Column(db.String(100))
    field_of_study = db.Column(db.String(100))
    start_date = db.Column(db.String(20))
    end_date = db.Column(db.String(20))
    grade = db.Column(db.String(50))
    description = db.Column(db.Text)

class WorkExperience(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    profile_id = db.Column(db.Integer, db.ForeignKey('profile.id'), nullable=False)
    company = db.Column(db.String(200), nullable=False)
    position = db.Column(db.String(100))
    location = db.Column(db.String(100))
    start_date = db.Column(db.String(20))
    end_date = db.Column(db.String(20))
    current = db.Column(db.Boolean, default=False)
    description = db.Column(db.Text)

class Skill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    profile_id = db.Column(db.Integer, db.ForeignKey('profile.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    proficiency = db.Column(db.String(50))

class Certification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    profile_id = db.Column(db.Integer, db.ForeignKey('profile.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    issuer = db.Column(db.String(200))
    issue_date = db.Column(db.String(20))
    credential_url = db.Column(db.String(300))

class Company(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    company_name = db.Column(db.String(200), nullable=False)
    contact_person = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    website = db.Column(db.String(200))
    industry = db.Column(db.String(100))
    company_size = db.Column(db.String(50))
    address = db.Column(db.Text)
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))
    country = db.Column(db.String(100))
    description = db.Column(db.Text)
    logo = db.Column(db.String(200))
    password_hash = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    internships = db.relationship('Internship', backref='company_profile', lazy=True, foreign_keys='Internship.company_id')

class Internship(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    company = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    requirements = db.Column(db.Text)
    location = db.Column(db.String(100))
    type = db.Column(db.String(50))
    stipend = db.Column(db.String(100))
    duration = db.Column(db.String(50))
    deadline = db.Column(db.String(20))
    application_link = db.Column(db.String(500))
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    company_id = db.Column(db.Integer, db.ForeignKey('company.id'), nullable=True)
    admin_managed = db.Column(db.Boolean, default=False)
    view_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    applications = db.relationship('Application', backref='internship', lazy=True, cascade='all, delete-orphan')

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    internship_id = db.Column(db.Integer, db.ForeignKey('internship.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')
    applied_at = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    action = db.Column(db.String(200), nullable=False)
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(50))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    admin = db.relationship('User', foreign_keys=[admin_id])

@login_manager.user_loader
def load_user(user_id):
    if session.get('user_type') == 'company':
        return Company.query.get(int(user_id))
    return User.query.get(int(user_id))

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or session.get('user_type') == 'company' or not hasattr(current_user, 'role') or current_user.role not in ['admin', 'super_admin']:
            flash('Access denied. Admin privileges required.')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def log_admin_action(action, details=''):
    if current_user.is_authenticated and session.get('user_type') != 'company' and hasattr(current_user, 'role') and current_user.role in ['admin', 'super_admin']:
        log = AuditLog(
            admin_id=current_user.id,
            action=action,
            details=details,
            ip_address=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()

@app.route('/')
def index():
    featured_students = Profile.query.filter_by(featured=True, status='approved').limit(12).all()
    active_internships = Internship.query.filter_by(is_active=True).order_by(Internship.created_at.desc()).limit(6).all()
    return render_template('index.html', featured_students=featured_students, internships=active_internships)

@app.route('/student/register', methods=['GET', 'POST'])
def student_register():
    if request.method == 'POST':
        email = request.form.get('email')
        name = request.form.get('name')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Passwords do not match.')
            return redirect(url_for('student_register'))
        
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered. Please login instead.')
            return redirect(url_for('student_login'))
        
        base_slug = generate_slug(name)
        slug = base_slug
        counter = 1
        while User.query.filter_by(slug=slug).first():
            slug = f'{base_slug}-{counter}'
            counter += 1
        
        user = User(
            email=email,
            name=name,
            slug=slug,
            role='student',
            password_hash=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()
        
        profile = Profile(user_id=user.id)
        db.session.add(profile)
        db.session.commit()
        
        login_user(user)
        flash('Registration successful! Please complete your profile.')
        return redirect(url_for('onboarding_step1'))
    
    return render_template('auth/student_register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.password_hash and check_password_hash(user.password_hash, password):
            if user.is_active:
                login_user(user)
                
                if user.role in ['admin', 'super_admin']:
                    log_admin_action('Admin Login', f'Admin {user.name} logged in')
                    return redirect(url_for('admin_dashboard'))
                else:
                    if not user.profile_completed:
                        return redirect(url_for('onboarding_step1'))
                    return redirect(url_for('student_dashboard'))
            else:
                flash('Your account has been deactivated.')
        else:
            flash('Invalid email or password.')
    
    return render_template('auth/login.html')

@app.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email, role='student').first()
        if user and user.password_hash and check_password_hash(user.password_hash, password):
            if user.is_active:
                login_user(user)
                if not user.profile_completed:
                    return redirect(url_for('onboarding_step1'))
                return redirect(url_for('student_dashboard'))
            else:
                flash('Your account has been deactivated.')
        else:
            flash('Invalid email or password.')
    
    return render_template('auth/student_login.html')

@app.route('/login/google')
def google_login():
    redirect_uri = url_for('google_callback', _external=True)
    return google.authorize_redirect(redirect_uri)

@app.route('/auth/google/callback')
def google_callback():
    token = google.authorize_access_token()
    user_info = token.get('userinfo')
    
    if user_info:
        user = User.query.filter_by(email=user_info['email']).first()
        if not user:
            name = user_info.get('name', '')
            base_slug = generate_slug(name)
            slug = base_slug
            counter = 1
            while User.query.filter_by(slug=slug).first():
                slug = f'{base_slug}-{counter}'
                counter += 1
            
            user = User(
                email=user_info['email'],
                name=name,
                slug=slug,
                role='student'
            )
            db.session.add(user)
            db.session.commit()
            
            profile = Profile(user_id=user.id)
            db.session.add(profile)
            db.session.commit()
            
            login_user(user)
            return redirect(url_for('onboarding_step1'))
        else:
            login_user(user)
            if user.role == 'student':
                if not user.profile_completed:
                    return redirect(url_for('onboarding_step1'))
                return redirect(url_for('student_dashboard'))
            else:
                return redirect(url_for('admin_dashboard'))
    
    flash('Authentication failed. Please try again.')
    return redirect(url_for('index'))

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        if user and user.role in ['admin', 'super_admin'] and check_password_hash(user.password_hash, password):
            if user.is_active:
                login_user(user)
                log_admin_action('Admin Login', f'Admin {user.name} logged in')
                return redirect(url_for('admin_dashboard'))
            else:
                flash('Your account has been deactivated.')
        else:
            flash('Invalid email or password.')
    
    return render_template('auth/admin_login.html')

@app.route('/logout')
@login_required
def logout():
    if session.get('user_type') != 'company' and hasattr(current_user, 'role') and current_user.role in ['admin', 'super_admin']:
        log_admin_action('Admin Logout', f'Admin {current_user.name} logged out')
    logout_user()
    session.pop('user_type', None)
    return redirect(url_for('index'))

@app.route('/company/register', methods=['GET', 'POST'])
def company_register():
    if request.method == 'POST':
        email = request.form.get('email')
        company_name = request.form.get('company_name')
        contact_person = request.form.get('contact_person')
        phone = request.form.get('phone')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Passwords do not match.')
            return redirect(url_for('company_register'))
        
        existing_company = Company.query.filter_by(email=email).first()
        if existing_company:
            flash('Email already registered. Please login instead.')
            return redirect(url_for('company_login'))
        
        company = Company(
            email=email,
            company_name=company_name,
            contact_person=contact_person,
            phone=phone,
            password_hash=generate_password_hash(password)
        )
        db.session.add(company)
        db.session.commit()
        
        session['user_type'] = 'company'
        login_user(company)
        flash('Registration successful! Welcome to StudentSmart.')
        return redirect(url_for('company_dashboard'))
    
    return render_template('auth/company_register.html')

@app.route('/company/login', methods=['GET', 'POST'])
def company_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        company = Company.query.filter_by(email=email).first()
        if company and company.password_hash and check_password_hash(company.password_hash, password):
            if company.is_active:
                session['user_type'] = 'company'
                login_user(company)
                return redirect(url_for('company_dashboard'))
            else:
                flash('Your company account has been deactivated.')
        else:
            flash('Invalid email or password.')
    
    return render_template('auth/company_login.html')

@app.route('/company/google')
def company_google_login():
    redirect_uri = url_for('company_google_callback', _external=True)
    return google.authorize_redirect(redirect_uri)

@app.route('/auth/company/google/callback')
def company_google_callback():
    token = google.authorize_access_token()
    user_info = token.get('userinfo')
    
    if user_info:
        company = Company.query.filter_by(email=user_info['email']).first()
        if not company:
            company = Company(
                email=user_info['email'],
                company_name=user_info.get('name', ''),
                contact_person=user_info.get('name', '')
            )
            db.session.add(company)
            db.session.commit()
        
        session['user_type'] = 'company'
        login_user(company)
        flash('Successfully logged in with Google!')
        return redirect(url_for('company_dashboard'))
    
    flash('Authentication failed. Please try again.')
    return redirect(url_for('company_login'))

def company_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or session.get('user_type') != 'company':
            flash('Access denied. Company account required.')
            return redirect(url_for('company_login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/company/dashboard')
@login_required
@company_required
def company_dashboard():
    company_jobs = Internship.query.filter_by(company_id=current_user.id).order_by(Internship.created_at.desc()).all()
    total_jobs = len(company_jobs)
    active_jobs = sum(1 for job in company_jobs if job.is_active)
    total_applications = sum(len(job.applications) for job in company_jobs)
    total_views = sum(job.view_count for job in company_jobs)
    
    return render_template('company/dashboard.html', 
                         company_jobs=company_jobs,
                         total_jobs=total_jobs,
                         active_jobs=active_jobs,
                         total_applications=total_applications,
                         total_views=total_views)

@app.route('/company/profile', methods=['GET', 'POST'])
@login_required
@company_required
def company_profile():
    if request.method == 'POST':
        current_user.company_name = request.form.get('company_name')
        current_user.contact_person = request.form.get('contact_person')
        current_user.phone = request.form.get('phone')
        current_user.website = request.form.get('website')
        current_user.industry = request.form.get('industry')
        current_user.company_size = request.form.get('company_size')
        current_user.address = request.form.get('address')
        current_user.city = request.form.get('city')
        current_user.state = request.form.get('state')
        current_user.country = request.form.get('country')
        current_user.description = request.form.get('description')
        
        if 'logo' in request.files:
            file = request.files['logo']
            if file and file.filename:
                filename = secure_filename(f"company_{current_user.id}_{file.filename}")
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'logos', filename)
                os.makedirs(os.path.dirname(filepath), exist_ok=True)
                file.save(filepath)
                
                img = Image.open(filepath)
                img.thumbnail((300, 300))
                img.save(filepath)
                current_user.logo = f"uploads/logos/{filename}"
        
        db.session.commit()
        flash('Company profile updated successfully!')
        return redirect(url_for('company_dashboard'))
    
    return render_template('company/profile.html')

@app.route('/company/post-job', methods=['GET', 'POST'])
@login_required
@company_required
def company_post_job():
    if request.method == 'POST':
        admin_managed = request.form.get('admin_managed') == 'on'
        
        internship = Internship(
            title=request.form.get('title'),
            company=current_user.company_name,
            description=request.form.get('description'),
            requirements=request.form.get('requirements'),
            location=request.form.get('location'),
            type=request.form.get('type'),
            stipend=request.form.get('stipend'),
            duration=request.form.get('duration'),
            deadline=request.form.get('deadline'),
            company_id=current_user.id,
            admin_managed=admin_managed,
            is_active=True
        )
        db.session.add(internship)
        db.session.commit()
        
        if admin_managed:
            flash('Job posted successfully! Our admin team will manage applications for you.')
        else:
            flash('Job posted successfully! You can manage applications from your dashboard.')
        return redirect(url_for('company_dashboard'))
    
    return render_template('company/post_job.html')

@app.route('/company/job/<int:job_id>')
@login_required
@company_required
def company_job_detail(job_id):
    job = Internship.query.get_or_404(job_id)
    if job.company_id != current_user.id:
        flash('Access denied.')
        return redirect(url_for('company_dashboard'))
    
    applications = Application.query.filter_by(internship_id=job_id).order_by(Application.applied_at.desc()).all()
    return render_template('company/job_detail.html', job=job, applications=applications)

@app.route('/company/job/<int:job_id>/toggle', methods=['POST'])
@login_required
@company_required
def company_toggle_job(job_id):
    job = Internship.query.get_or_404(job_id)
    if job.company_id != current_user.id:
        flash('Access denied.')
        return redirect(url_for('company_dashboard'))
    
    job.is_active = not job.is_active
    db.session.commit()
    status = 'activated' if job.is_active else 'deactivated'
    flash(f'Job {status} successfully!')
    return redirect(url_for('company_dashboard'))

@app.route('/onboarding/step1', methods=['GET', 'POST'])
@login_required
def onboarding_step1():
    if request.method == 'POST':
        session['step1_data'] = {
            'phone': request.form.get('phone'),
            'college': request.form.get('college'),
            'state': request.form.get('state'),
            'city': request.form.get('city'),
            'bio': request.form.get('bio'),
            'linkedin_url': request.form.get('linkedin_url'),
            'github_url': request.form.get('github_url'),
            'portfolio_url': request.form.get('portfolio_url'),
            'availability': request.form.get('availability')
        }
        return redirect(url_for('onboarding_step2'))
    
    step1_data = session.get('step1_data', {})
    return render_template('student/onboarding_step1.html', step1_data=step1_data)

@app.route('/onboarding/step2', methods=['GET', 'POST'])
@login_required
def onboarding_step2():
    if request.method == 'POST':
        session['step2_data'] = request.form.to_dict(flat=False)
        return redirect(url_for('onboarding_step3'))
    
    step1_data = session.get('step1_data', {})
    step2_data = session.get('step2_data', {})
    return render_template('student/onboarding_step2.html', step1_data=step1_data, step2_data=step2_data)

@app.route('/onboarding/step3', methods=['GET', 'POST'])
@login_required
def onboarding_step3():
    if request.method == 'POST':
        session['step3_data'] = request.form.to_dict(flat=False)
        return redirect(url_for('onboarding_step4'))
    
    step1_data = session.get('step1_data', {})
    step2_data = session.get('step2_data', {})
    step3_data = session.get('step3_data', {})
    return render_template('student/onboarding_step3.html', step1_data=step1_data, step2_data=step2_data, step3_data=step3_data)

@app.route('/onboarding/step4', methods=['GET', 'POST'])
@login_required
def onboarding_step4():
    if request.method == 'POST':
        session['step4_data'] = request.form.to_dict(flat=False)
        return redirect(url_for('onboarding_complete'))
    
    step1_data = session.get('step1_data', {})
    step2_data = session.get('step2_data', {})
    step3_data = session.get('step3_data', {})
    step4_data = session.get('step4_data', {})
    return render_template('student/onboarding_step4.html', step1_data=step1_data, step2_data=step2_data, step3_data=step3_data, step4_data=step4_data)

@app.route('/onboarding/complete', methods=['GET', 'POST'])
@login_required
def onboarding_complete():
    if request.method == 'POST':
        profile = current_user.profile
        
        step1 = session.get('step1_data', {})
        for key, value in step1.items():
            setattr(profile, key, value)
        
        if 'profile_photo' in request.files:
            file = request.files['profile_photo']
            if file and file.filename:
                filename = secure_filename(f"{current_user.id}_{file.filename}")
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'profile_photos', filename)
                file.save(filepath)
                
                img = Image.open(filepath)
                img.thumbnail((500, 500))
                img.save(filepath)
                profile.profile_photo = f"uploads/profile_photos/{filename}"
        
        if 'resume' in request.files:
            file = request.files['resume']
            if file and file.filename:
                filename = secure_filename(f"{current_user.id}_{file.filename}")
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'resumes', filename)
                file.save(filepath)
                profile.resume = f"uploads/resumes/{filename}"
        
        step2 = session.get('step2_data', {})
        if 'institution[]' in step2:
            for i in range(len(step2['institution[]'])):
                edu = Education(
                    profile_id=profile.id,
                    institution=step2['institution[]'][i],
                    degree=step2.get('degree[]', [''])[i],
                    field_of_study=step2.get('field_of_study[]', [''])[i],
                    start_date=step2.get('edu_start_date[]', [''])[i],
                    end_date=step2.get('edu_end_date[]', [''])[i],
                    grade=step2.get('grade[]', [''])[i]
                )
                db.session.add(edu)
        
        step3 = session.get('step3_data', {})
        if 'company[]' in step3:
            for i in range(len(step3['company[]'])):
                exp = WorkExperience(
                    profile_id=profile.id,
                    company=step3['company[]'][i],
                    position=step3.get('position[]', [''])[i],
                    location=step3.get('exp_location[]', [''])[i],
                    start_date=step3.get('exp_start_date[]', [''])[i],
                    end_date=step3.get('exp_end_date[]', [''])[i],
                    description=step3.get('exp_description[]', [''])[i]
                )
                db.session.add(exp)
        
        step4 = session.get('step4_data', {})
        if 'skill_name[]' in step4:
            for i in range(len(step4['skill_name[]'])):
                skill = Skill(
                    profile_id=profile.id,
                    name=step4['skill_name[]'][i],
                    proficiency=step4.get('proficiency[]', [''])[i]
                )
                db.session.add(skill)
        
        if 'cert_name[]' in step4:
            for i in range(len(step4['cert_name[]'])):
                cert = Certification(
                    profile_id=profile.id,
                    name=step4['cert_name[]'][i],
                    issuer=step4.get('cert_issuer[]', [''])[i],
                    issue_date=step4.get('cert_date[]', [''])[i],
                    credential_url=step4.get('cert_url[]', [''])[i]
                )
                db.session.add(cert)
        
        current_user.profile_completed = True
        db.session.commit()
        
        session.pop('step1_data', None)
        session.pop('step2_data', None)
        session.pop('step3_data', None)
        session.pop('step4_data', None)
        
        flash('Profile completed successfully!')
        return redirect(url_for('student_dashboard'))
    
    return render_template('student/onboarding_complete.html')

@app.route('/student/dashboard')
@login_required
def student_dashboard():
    if session.get('user_type') == 'company' or not hasattr(current_user, 'role') or current_user.role != 'student':
        flash('Access denied. Student account required.')
        return redirect(url_for('index'))
    
    applications = Application.query.filter_by(student_id=current_user.id).order_by(Application.applied_at.desc()).all()
    profile_completion = calculate_profile_completion(current_user.profile)
    
    return render_template('student/dashboard.html', applications=applications, profile_completion=profile_completion)

@app.route('/student/profile/<slug>')
def student_profile(slug):
    user = User.query.filter_by(slug=slug, role='student').first_or_404()
    return render_template('student/profile.html', student=user)

@app.route('/profile/<slug>/download-pdf')
def download_profile_pdf(slug):
    user = User.query.filter_by(slug=slug, role='student').first_or_404()
    
    from io import BytesIO
    from flask import make_response
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from datetime import datetime
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=letter, 
        rightMargin=72, 
        leftMargin=72, 
        topMargin=72, 
        bottomMargin=18,
        title=f"{user.name} - Resume",
        author="StudentSmart",
        subject=f"Resume for {user.name}"
    )
    
    Story = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1f2937'),
        spaceAfter=12,
        alignment=TA_CENTER
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#374151'),
        spaceAfter=10,
        spaceBefore=15
    )
    
    Story.append(Paragraph(user.name, title_style))
    
    contact_info = f"{user.email}"
    if user.profile.phone:
        contact_info += f" | {user.profile.phone}"
    if user.profile.city and user.profile.state:
        contact_info += f" | {user.profile.city}, {user.profile.state}"
    Story.append(Paragraph(contact_info, styles['Normal']))
    Story.append(Spacer(1, 12))
    
    if user.profile.linkedin_url or user.profile.github_url or user.profile.portfolio_url:
        links = []
        if user.profile.linkedin_url:
            links.append(f"LinkedIn: {user.profile.linkedin_url}")
        if user.profile.github_url:
            links.append(f"GitHub: {user.profile.github_url}")
        if user.profile.portfolio_url:
            links.append(f"Portfolio: {user.profile.portfolio_url}")
        Story.append(Paragraph(" | ".join(links), styles['Normal']))
        Story.append(Spacer(1, 12))
    
    if user.profile.bio:
        Story.append(Paragraph("About", heading_style))
        Story.append(Paragraph(user.profile.bio, styles['Normal']))
        Story.append(Spacer(1, 12))
    
    if user.profile.educations:
        Story.append(Paragraph("Education", heading_style))
        for edu in user.profile.educations:
            edu_text = f"<b>{edu.degree} in {edu.field_of_study}</b><br/>{edu.institution}<br/>{edu.start_date} - {edu.end_date}"
            if edu.grade:
                edu_text += f" | Grade: {edu.grade}"
            Story.append(Paragraph(edu_text, styles['Normal']))
            Story.append(Spacer(1, 8))
    
    if user.profile.experiences:
        Story.append(Paragraph("Experience", heading_style))
        for exp in user.profile.experiences:
            exp_text = f"<b>{exp.position}</b><br/>{exp.company}"
            if exp.location:
                exp_text += f" | {exp.location}"
            exp_text += f"<br/>{exp.start_date} - {exp.end_date}"
            if exp.description:
                exp_text += f"<br/>{exp.description}"
            Story.append(Paragraph(exp_text, styles['Normal']))
            Story.append(Spacer(1, 8))
    
    if user.profile.skills:
        Story.append(Paragraph("Skills", heading_style))
        skills_text = ", ".join([f"{skill.name} ({skill.proficiency})" if skill.proficiency else skill.name for skill in user.profile.skills])
        Story.append(Paragraph(skills_text, styles['Normal']))
        Story.append(Spacer(1, 12))
    
    if user.profile.certifications:
        Story.append(Paragraph("Certifications", heading_style))
        for cert in user.profile.certifications:
            cert_text = f"<b>{cert.name}</b><br/>{cert.issuer} | {cert.issue_date}"
            Story.append(Paragraph(cert_text, styles['Normal']))
            Story.append(Spacer(1, 8))
    
    doc.build(Story)
    buffer.seek(0)
    
    response = make_response(buffer.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename="{user.name.replace(" ", "_")}_Resume.pdf"'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    
    return response

@app.route('/student/edit-profile', methods=['GET'])
@login_required
def edit_profile():
    if session.get('user_type') == 'company' or not hasattr(current_user, 'role') or current_user.role != 'student':
        flash('Access denied. Student account required.')
        return redirect(url_for('index'))
    
    return render_template('student/edit_profile.html')

@app.route('/student/update-basic-info', methods=['POST'])
@login_required
def update_basic_info():
    if session.get('user_type') == 'company' or not hasattr(current_user, 'role') or current_user.role != 'student':
        flash('Access denied.')
        return redirect(url_for('index'))
    
    profile = current_user.profile
    profile.phone = request.form.get('phone')
    profile.college = request.form.get('college')
    profile.state = request.form.get('state')
    profile.city = request.form.get('city')
    profile.bio = request.form.get('bio')
    profile.linkedin_url = request.form.get('linkedin_url')
    profile.github_url = request.form.get('github_url')
    profile.portfolio_url = request.form.get('portfolio_url')
    profile.availability = request.form.get('availability')
    
    if 'profile_photo' in request.files:
        file = request.files['profile_photo']
        if file and file.filename:
            filename = secure_filename(f"{current_user.id}_{file.filename}")
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'profile_photos', filename)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            file.save(filepath)
            
            img = Image.open(filepath)
            img.thumbnail((500, 500))
            img.save(filepath)
            profile.profile_photo = f"uploads/profile_photos/{filename}"
    
    if 'resume' in request.files:
        file = request.files['resume']
        if file and file.filename:
            filename = secure_filename(f"{current_user.id}_{file.filename}")
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'resumes', filename)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            file.save(filepath)
            profile.resume = f"uploads/resumes/{filename}"
    
    db.session.commit()
    flash('Profile updated successfully!', 'success')
    return redirect(url_for('edit_profile'))

@app.route('/student/add-education', methods=['POST'])
@login_required
def add_education():
    if session.get('user_type') == 'company' or not hasattr(current_user, 'role') or current_user.role != 'student':
        flash('Access denied.')
        return redirect(url_for('index'))
    
    education = Education(
        profile_id=current_user.profile.id,
        institution=request.form.get('institution'),
        degree=request.form.get('degree'),
        field_of_study=request.form.get('field_of_study'),
        start_date=request.form.get('start_date'),
        end_date=request.form.get('end_date'),
        grade=request.form.get('grade'),
        description=request.form.get('description')
    )
    db.session.add(education)
    db.session.commit()
    flash('Education added successfully!', 'success')
    return redirect(url_for('edit_profile') + '#education')

@app.route('/student/delete-education/<int:id>', methods=['POST'])
@login_required
def delete_education(id):
    education = Education.query.get_or_404(id)
    if education.profile.user_id != current_user.id:
        flash('Access denied.')
        return redirect(url_for('edit_profile'))
    
    db.session.delete(education)
    db.session.commit()
    flash('Education deleted successfully!', 'success')
    return redirect(url_for('edit_profile') + '#education')

@app.route('/student/add-experience', methods=['POST'])
@login_required
def add_experience():
    if session.get('user_type') == 'company' or not hasattr(current_user, 'role') or current_user.role != 'student':
        flash('Access denied.')
        return redirect(url_for('index'))
    
    experience = WorkExperience(
        profile_id=current_user.profile.id,
        company=request.form.get('company'),
        position=request.form.get('position'),
        location=request.form.get('location'),
        start_date=request.form.get('start_date'),
        end_date=request.form.get('end_date') if not request.form.get('current') else None,
        current=True if request.form.get('current') else False,
        description=request.form.get('description')
    )
    db.session.add(experience)
    db.session.commit()
    flash('Experience added successfully!', 'success')
    return redirect(url_for('edit_profile') + '#experience')

@app.route('/student/delete-experience/<int:id>', methods=['POST'])
@login_required
def delete_experience(id):
    experience = WorkExperience.query.get_or_404(id)
    if experience.profile.user_id != current_user.id:
        flash('Access denied.')
        return redirect(url_for('edit_profile'))
    
    db.session.delete(experience)
    db.session.commit()
    flash('Experience deleted successfully!', 'success')
    return redirect(url_for('edit_profile') + '#experience')

@app.route('/student/add-skill', methods=['POST'])
@login_required
def add_skill():
    if session.get('user_type') == 'company' or not hasattr(current_user, 'role') or current_user.role != 'student':
        flash('Access denied.')
        return redirect(url_for('index'))
    
    skill = Skill(
        profile_id=current_user.profile.id,
        name=request.form.get('name'),
        proficiency=request.form.get('proficiency')
    )
    db.session.add(skill)
    db.session.commit()
    flash('Skill added successfully!', 'success')
    return redirect(url_for('edit_profile') + '#skills')

@app.route('/student/delete-skill/<int:id>', methods=['POST'])
@login_required
def delete_skill(id):
    skill = Skill.query.get_or_404(id)
    if skill.profile.user_id != current_user.id:
        flash('Access denied.')
        return redirect(url_for('edit_profile'))
    
    db.session.delete(skill)
    db.session.commit()
    flash('Skill deleted successfully!', 'success')
    return redirect(url_for('edit_profile') + '#skills')

@app.route('/student/add-certification', methods=['POST'])
@login_required
def add_certification():
    if session.get('user_type') == 'company' or not hasattr(current_user, 'role') or current_user.role != 'student':
        flash('Access denied.')
        return redirect(url_for('index'))
    
    certification = Certification(
        profile_id=current_user.profile.id,
        name=request.form.get('name'),
        issuer=request.form.get('issuer'),
        issue_date=request.form.get('issue_date'),
        credential_url=request.form.get('credential_url')
    )
    db.session.add(certification)
    db.session.commit()
    flash('Certification added successfully!', 'success')
    return redirect(url_for('edit_profile') + '#certifications')

@app.route('/student/delete-certification/<int:id>', methods=['POST'])
@login_required
def delete_certification(id):
    certification = Certification.query.get_or_404(id)
    if certification.profile.user_id != current_user.id:
        flash('Access denied.')
        return redirect(url_for('edit_profile'))
    
    db.session.delete(certification)
    db.session.commit()
    flash('Certification deleted successfully!', 'success')
    return redirect(url_for('edit_profile') + '#certifications')

@app.route('/internships')
def internships():
    active_internships = Internship.query.filter_by(is_active=True).order_by(Internship.created_at.desc()).all()
    return render_template('student/internships.html', internships=active_internships)

@app.route('/internship/<int:id>')
def internship_detail(id):
    internship = Internship.query.get_or_404(id)
    
    internship.view_count += 1
    db.session.commit()
    
    has_applied = False
    if current_user.is_authenticated:
        has_applied = Application.query.filter_by(student_id=current_user.id, internship_id=id).first() is not None
    return render_template('student/internship_detail.html', internship=internship, has_applied=has_applied)

@app.route('/apply/<int:internship_id>', methods=['POST'])
@login_required
def apply_internship(internship_id):
    if session.get('user_type') == 'company' or not hasattr(current_user, 'role') or current_user.role != 'student':
        flash('Only students can apply for internships.')
        return redirect(url_for('internships'))
    
    if not current_user.profile_completed:
        flash('Please complete your profile before applying.')
        return redirect(url_for('onboarding_step1'))
    
    existing_app = Application.query.filter_by(student_id=current_user.id, internship_id=internship_id).first()
    if existing_app:
        flash('You have already applied for this internship.')
        return redirect(url_for('internship_detail', id=internship_id))
    
    application = Application(
        student_id=current_user.id,
        internship_id=internship_id,
        status='pending'
    )
    db.session.add(application)
    db.session.commit()
    
    flash('Application submitted successfully!')
    return redirect(url_for('student_dashboard'))

@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    total_students = User.query.filter_by(role='student').count()
    total_applications = Application.query.count()
    pending_profiles = Profile.query.filter_by(status='pending').count()
    active_internships = Internship.query.filter_by(is_active=True).count()
    
    state_stats_raw = db.session.query(Profile.state, db.func.count(Profile.id)).group_by(Profile.state).all()
    state_stats = [{'state': state or 'Unknown', 'count': count} for state, count in state_stats_raw]
    
    college_stats_raw = db.session.query(Profile.college, db.func.count(Profile.id)).group_by(Profile.college).order_by(db.func.count(Profile.id).desc()).limit(10).all()
    college_stats = [{'college': college or 'Unknown', 'count': count} for college, count in college_stats_raw]
    
    recent_logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(20).all()
    
    return render_template('admin/dashboard.html',
                         total_students=total_students,
                         total_applications=total_applications,
                         pending_profiles=pending_profiles,
                         active_internships=active_internships,
                         state_stats=state_stats,
                         college_stats=college_stats,
                         recent_logs=recent_logs)

@app.route('/admin/students')
@login_required
@admin_required
def admin_students():
    college_filter = request.args.get('college', '')
    state_filter = request.args.get('state', '')
    search_query = request.args.get('search', '')
    
    query = User.query.filter_by(role='student').join(Profile)
    
    if college_filter:
        query = query.filter(Profile.college.ilike(f'%{college_filter}%'))
    if state_filter:
        query = query.filter(Profile.state.ilike(f'%{state_filter}%'))
    if search_query:
        query = query.filter(
            db.or_(
                User.name.ilike(f'%{search_query}%'),
                User.email.ilike(f'%{search_query}%')
            )
        )
    
    students = query.order_by(User.created_at.desc()).all()
    colleges = db.session.query(Profile.college).distinct().filter(Profile.college != None).all()
    states = db.session.query(Profile.state).distinct().filter(Profile.state != None).all()
    
    return render_template('admin/students.html', 
                         students=students, 
                         colleges=[c[0] for c in colleges],
                         states=[s[0] for s in states])

@app.route('/admin/student/<int:id>')
@login_required
@admin_required
def admin_student_detail(id):
    user = User.query.get_or_404(id)
    if user.role != 'student':
        flash('User not found.')
        return redirect(url_for('admin_students'))
    
    return render_template('admin/student_detail.html', student=user)

@app.route('/admin/student/<int:id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_student(id):
    user = User.query.get_or_404(id)
    user.profile.status = 'approved'
    db.session.commit()
    
    log_admin_action('Approve Student', f'Approved student: {user.name} ({user.email})')
    flash(f'Student {user.name} has been approved.')
    return redirect(url_for('admin_student_detail', id=id))

@app.route('/admin/student/<int:id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_student(id):
    user = User.query.get_or_404(id)
    user.profile.status = 'rejected'
    db.session.commit()
    
    log_admin_action('Reject Student', f'Rejected student: {user.name} ({user.email})')
    flash(f'Student {user.name} has been rejected.')
    return redirect(url_for('admin_student_detail', id=id))

@app.route('/admin/student/<int:id>/feature', methods=['POST'])
@login_required
@admin_required
def toggle_featured(id):
    user = User.query.get_or_404(id)
    user.profile.featured = not user.profile.featured
    db.session.commit()
    
    action = 'Featured' if user.profile.featured else 'Unfeatured'
    log_admin_action(f'{action} Student', f'{action} student: {user.name} ({user.email})')
    flash(f'Student {user.name} has been {action.lower()}.')
    return redirect(url_for('admin_student_detail', id=id))

@app.route('/admin/companies')
@login_required
@admin_required
def admin_companies():
    companies = Company.query.order_by(Company.created_at.desc()).all()
    total_companies = len(companies)
    verified_companies = sum(1 for c in companies if c.is_verified)
    active_companies = sum(1 for c in companies if c.is_active)
    
    return render_template('admin/companies.html', 
                         companies=companies,
                         total_companies=total_companies,
                         verified_companies=verified_companies,
                         active_companies=active_companies)

@app.route('/admin/company/<int:id>')
@login_required
@admin_required
def admin_company_detail(id):
    company = Company.query.get_or_404(id)
    company_jobs = Internship.query.filter_by(company_id=id).order_by(Internship.created_at.desc()).all()
    total_applications = sum(len(job.applications) for job in company_jobs)
    
    return render_template('admin/company_detail.html', 
                         company=company, 
                         company_jobs=company_jobs,
                         total_applications=total_applications)

@app.route('/admin/company/<int:id>/verify', methods=['POST'])
@login_required
@admin_required
def admin_verify_company(id):
    company = Company.query.get_or_404(id)
    company.is_verified = not company.is_verified
    db.session.commit()
    
    action = 'Verified' if company.is_verified else 'Unverified'
    log_admin_action(f'{action} Company', f'{action} company: {company.company_name}')
    flash(f'Company {company.company_name} has been {action.lower()}.')
    return redirect(url_for('admin_company_detail', id=id))

@app.route('/admin/company/<int:id>/toggle-active', methods=['POST'])
@login_required
@admin_required
def admin_toggle_company(id):
    company = Company.query.get_or_404(id)
    company.is_active = not company.is_active
    db.session.commit()
    
    status = 'activated' if company.is_active else 'deactivated'
    log_admin_action(f'{status.title()} Company', f'{status.title()} company: {company.company_name}')
    flash(f'Company {company.company_name} has been {status}.')
    return redirect(url_for('admin_company_detail', id=id))

@app.route('/admin/internships')
@login_required
@admin_required
def admin_internships():
    internships = Internship.query.order_by(Internship.created_at.desc()).all()
    return render_template('admin/internships.html', internships=internships)

@app.route('/admin/internship/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_internship():
    if request.method == 'POST':
        internship = Internship(
            title=request.form.get('title'),
            company=request.form.get('company'),
            description=request.form.get('description'),
            requirements=request.form.get('requirements'),
            location=request.form.get('location'),
            type=request.form.get('type'),
            stipend=request.form.get('stipend'),
            duration=request.form.get('duration'),
            deadline=request.form.get('deadline'),
            application_link=request.form.get('application_link'),
            created_by=current_user.id
        )
        db.session.add(internship)
        db.session.commit()
        
        log_admin_action('Create Internship', f'Created internship: {internship.title} at {internship.company}')
        flash('Internship created successfully!')
        return redirect(url_for('admin_internships'))
    
    return render_template('admin/create_internship.html')

@app.route('/admin/internship/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_internship(id):
    internship = Internship.query.get_or_404(id)
    
    if request.method == 'POST':
        internship.title = request.form.get('title')
        internship.company = request.form.get('company')
        internship.description = request.form.get('description')
        internship.requirements = request.form.get('requirements')
        internship.location = request.form.get('location')
        internship.type = request.form.get('type')
        internship.stipend = request.form.get('stipend')
        internship.duration = request.form.get('duration')
        internship.deadline = request.form.get('deadline')
        internship.application_link = request.form.get('application_link')
        db.session.commit()
        
        log_admin_action('Edit Internship', f'Edited internship: {internship.title} at {internship.company}')
        flash('Internship updated successfully!')
        return redirect(url_for('admin_internships'))
    
    return render_template('admin/edit_internship.html', internship=internship)

@app.route('/admin/internship/<int:id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_internship(id):
    internship = Internship.query.get_or_404(id)
    internship.is_active = not internship.is_active
    db.session.commit()
    
    status = 'activated' if internship.is_active else 'deactivated'
    log_admin_action('Toggle Internship', f'{status.capitalize()} internship: {internship.title}')
    flash(f'Internship {status}!')
    return redirect(url_for('admin_internships'))

@app.route('/admin/internship/<int:id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_internship(id):
    internship = Internship.query.get_or_404(id)
    title = internship.title
    db.session.delete(internship)
    db.session.commit()
    
    log_admin_action('Delete Internship', f'Deleted internship: {title}')
    flash('Internship deleted successfully!')
    return redirect(url_for('admin_internships'))

@app.route('/admin/applications')
@login_required
@admin_required
def admin_applications():
    applications = Application.query.order_by(Application.applied_at.desc()).all()
    return render_template('admin/applications.html', applications=applications)

@app.route('/admin/application/<int:id>/status', methods=['POST'])
@login_required
@admin_required
def update_application_status(id):
    application = Application.query.get_or_404(id)
    new_status = request.form.get('status')
    application.status = new_status
    application.notes = request.form.get('notes', '')
    db.session.commit()
    
    log_admin_action('Update Application Status', 
                    f'Updated application #{id} status to {new_status} for student {application.applicant.name}')
    flash('Application status updated!')
    return redirect(url_for('admin_applications'))

@app.route('/admin/users')
@login_required
@admin_required
def admin_users():
    admins = User.query.filter(User.role.in_(['admin', 'super_admin'])).all()
    return render_template('admin/users.html', admins=admins)

@app.route('/admin/user/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_admin_user():
    if request.method == 'POST':
        email = request.form.get('email')
        name = request.form.get('name')
        password = request.form.get('password')
        role = request.form.get('role', 'admin')
        
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('User with this email already exists.')
            return redirect(url_for('create_admin_user'))
        
        user = User(
            email=email,
            name=name,
            role=role,
            password_hash=generate_password_hash(password),
            profile_completed=True
        )
        db.session.add(user)
        db.session.commit()
        
        log_admin_action('Create User', f'Created {role} user: {name} ({email})')
        flash(f'{role.capitalize()} user created successfully!')
        return redirect(url_for('admin_users'))
    
    return render_template('admin/create_user.html')

@app.route('/admin/user/<int:id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_user(id):
    user = User.query.get_or_404(id)
    if user.id == current_user.id:
        flash('You cannot deactivate your own account.')
        return redirect(url_for('admin_users'))
    
    user.is_active = not user.is_active
    db.session.commit()
    
    status = 'activated' if user.is_active else 'deactivated'
    log_admin_action('Toggle User', f'{status.capitalize()} user: {user.name} ({user.email})')
    flash(f'User {status}!')
    return redirect(url_for('admin_users'))

@app.route('/admin/audit-logs')
@login_required
@admin_required
def audit_logs():
    page = request.args.get('page', 1, type=int)
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).paginate(page=page, per_page=50, error_out=False)
    return render_template('admin/audit_logs.html', logs=logs)

def calculate_profile_completion(profile):
    if not profile:
        return 0
    
    total_fields = 15
    filled_fields = 0
    
    if profile.phone: filled_fields += 1
    if profile.college: filled_fields += 1
    if profile.state: filled_fields += 1
    if profile.bio: filled_fields += 1
    if profile.profile_photo: filled_fields += 1
    if profile.resume: filled_fields += 1
    if profile.linkedin_url: filled_fields += 1
    if profile.availability: filled_fields += 1
    if profile.educations: filled_fields += 2
    if profile.experiences: filled_fields += 2
    if profile.skills: filled_fields += 2
    if profile.certifications: filled_fields += 1
    
    return int((filled_fields / total_fields) * 100)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        admin = User.query.filter_by(email='admin@studentsmart.co.in').first()
        if not admin:
            admin = User(
                email='admin@studentsmart.co.in',
                name='Admin User',
                role='super_admin',
                password_hash=generate_password_hash('admin123'),
                profile_completed=True,
                is_active=True
            )
            db.session.add(admin)
            db.session.commit()
            print('Default admin created: admin@studentsmart.co.in / admin123')
    
    app.run(host='0.0.0.0', port=5000, debug=True)
