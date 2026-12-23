import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your_super_secret_key_change_this_in_production'  # প্রোডাকশনে পরিবর্তন করুন

DB_NAME = 'database.db'

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    # সাইটের সাধারণ তথ্য ও Google Ads সেটিংস
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY,
        company_name TEXT,
        hero_title TEXT,
        hero_subtitle TEXT,
        contact_email TEXT,
        contact_phone TEXT,
        google_ads_id TEXT,
        conversion_label TEXT
    )''')

    # সার্ভিস লিস্ট (খালি থাকে যতক্ষণ অ্যাডমিন নিজে যোগ না করে)
    c.execute('''CREATE TABLE IF NOT EXISTS services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        description TEXT
    )''')

    # পোর্টফোলিও / প্রজেক্ট লিস্ট
    c.execute('''CREATE TABLE IF NOT EXISTS portfolio (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        category TEXT,
        description TEXT,
        result TEXT
    )''')

    # টেস্টিমোনিয়াল (ক্লায়েন্টের আসল মতামত — অ্যাডমিন প্যানেল থেকে যোগ করা হয়)
    c.execute('''CREATE TABLE IF NOT EXISTS testimonials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        role TEXT,
        text TEXT,
        photo TEXT
    )''')

    # টিম মেম্বার (আসল টিম — অ্যাডমিন প্যানেল থেকে যোগ করা হয়)
    c.execute('''CREATE TABLE IF NOT EXISTS team (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        role TEXT,
        photo TEXT
    )''')

    # প্রাইসিং প্ল্যান (অ্যাডমিন প্যানেল থেকে যোগ করা হয়)
    c.execute('''CREATE TABLE IF NOT EXISTS pricing (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        price TEXT,
        period TEXT,
        description TEXT,
        features TEXT,
        popular INTEGER DEFAULT 0
    )''')

    # রোল-বেইসড ইউজার (admin / client)
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        email TEXT,
        role TEXT NOT NULL DEFAULT 'client',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # কন্টাক্ট ফর্ম লিডস (Google Ads থেকে আসা ক্লায়েন্টদের তথ্য)
    c.execute('''CREATE TABLE IF NOT EXISTS leads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        phone TEXT,
        message TEXT,
        status TEXT DEFAULT 'New',
        user_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # পুরনো leads টেবিলে নতুন কলাম যোগ করা (যদি না থাকে)
    cols = [r[1] for r in c.execute("PRAGMA table_info(leads)").fetchall()]
    if 'status' not in cols:
        c.execute("ALTER TABLE leads ADD COLUMN status TEXT DEFAULT 'New'")
    if 'user_id' not in cols:
        c.execute("ALTER TABLE leads ADD COLUMN user_id INTEGER")

    # ডিফল্ট সেটিংস (কোনো ফেক ডেটা নয় — শুধু ব্র্যান্ড আর হিরো কপি)
    c.execute('SELECT COUNT(*) FROM settings')
    if c.fetchone()[0] == 0:
        c.execute('''INSERT INTO settings (id, company_name, hero_title, hero_subtitle, contact_email, contact_phone, google_ads_id, conversion_label)
                     VALUES (1, 'Piccoit', 'We build websites that bring customers to your business.', 'Piccoit is a small web development team in Dhaka. We build fast websites, online shops and Google Ads campaigns for Bangladeshi businesses, and we pick up the phone when you call.', 'info@piccoit.com', '', 'AW-XXXXXXXXX', 'YYYYYYYYYYYYY')''')
    # পুরনো প্লেসহোল্ডার ফোন নম্বর থাকলে খালি করে দেওয়া (ফেক নম্বর দেখানো যাবে না)
    c.execute("UPDATE settings SET contact_phone = '' WHERE contact_phone = '+880 1700-000000'")

    # ডিফল্ট অ্যাডমিন ইউজার (আগের হার্ডকোড করা admin/admin123 — হ্যাশ করে সংরক্ষিত)
    c.execute('SELECT COUNT(*) FROM users')
    if c.fetchone()[0] == 0:
        c.execute('INSERT INTO users (username, password_hash, email, role) VALUES (?, ?, ?, ?)',
                  ('admin', generate_password_hash('admin123'), '', 'admin'))

    conn.commit()
    conn.close()

# ---------------- অথেনটিকেশন হেল্পার ----------------

def current_user():
    if not session.get('user_id'):
        return None
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()
    return user

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user():
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = current_user()
        if not user:
            return redirect(url_for('login'))
        if user['role'] != 'admin':
            return redirect(url_for('client_panel'))
        return f(*args, **kwargs)
    return decorated_function

def client_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = current_user()
        if not user:
            return redirect(url_for('login'))
        if user['role'] != 'client':
            return redirect(url_for('admin_panel'))
        return f(*args, **kwargs)
    return decorated_function

# ---------------- পাবলিক রাউটস ----------------

@app.route('/')
def index():
    conn = get_db()
    settings = conn.execute('SELECT * FROM settings WHERE id = 1').fetchone()
    services = conn.execute('SELECT * FROM services').fetchall()
    portfolio = conn.execute('SELECT * FROM portfolio').fetchall()
    testimonials = conn.execute('SELECT * FROM testimonials').fetchall()
    team = conn.execute('SELECT * FROM team').fetchall()
    pricing = conn.execute('SELECT * FROM pricing').fetchall()
    conn.close()
    return render_template('index.html', settings=settings, services=services,
                           portfolio=portfolio, testimonials=testimonials,
                           team=team, pricing=pricing)

@app.route('/contact', methods=['POST'])
def contact():
    name = request.form.get('name')
    email = request.form.get('email')
    phone = request.form.get('phone')
    message = request.form.get('message')

    conn = get_db()
    # ইমেইল কোনো ক্লায়েন্ট অ্যাকাউন্টের সাথে মিললে লিডটি তার সাথে লিংক করা হয়
    user = conn.execute("SELECT id FROM users WHERE email = ? AND role = 'client'", (email,)).fetchone()
    user_id = user['id'] if user else None
    conn.execute('INSERT INTO leads (name, email, phone, message, user_id) VALUES (?, ?, ?, ?, ?)',
                 (name, email, phone, message, user_id))
    conn.commit()
    conn.close()

    # Google Ads Conversion ট্র্যাক করার জন্য ফ্ল্যাশ মেসেজ বা সেশন ফ্ল্যাগ
    session['lead_submitted'] = True
    flash('Thank you! Your message has been received. Our team will contact you within 24 hours.', 'success')
    return redirect(url_for('index') + '#contact')

# ---------------- লগইন / লগআউট (অ্যাডমিন + ক্লায়েন্ট একই পেজ) ----------------

@app.route('/manage-site/login', methods=['GET', 'POST'])
def login():
    user = current_user()
    if user:
        return redirect(url_for('admin_panel' if user['role'] == 'admin' else 'client_panel'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            return redirect(url_for('admin_panel' if user['role'] == 'admin' else 'client_panel'))
        flash('ভুল ইউজারনেম বা পাসওয়ার্ড!', 'error')
    return render_template('login.html')

@app.route('/manage-site/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/change-password', methods=['POST'])
@login_required
def change_password():
    user = current_user()
    current = request.form.get('current_password')
    new = request.form.get('new_password')
    confirm = request.form.get('confirm_password')
    anchor = '#section-settings' if user['role'] == 'admin' else '#section-profile'
    target = 'admin_panel' if user['role'] == 'admin' else 'client_panel'
    if not check_password_hash(user['password_hash'], current):
        flash('Current password is wrong.', 'error')
    elif not new or len(new) < 6:
        flash('New password must be at least 6 characters.', 'error')
    elif new != confirm:
        flash('New passwords do not match.', 'error')
    else:
        conn = get_db()
        conn.execute('UPDATE users SET password_hash = ? WHERE id = ?',
                     (generate_password_hash(new), user['id']))
        conn.commit()
        conn.close()
        flash('Password changed successfully.', 'success')
    return redirect(url_for(target) + anchor)

# ---------------- অ্যাডমিন প্যানেল ----------------

@app.route('/manage-site')
@admin_required
def admin_panel():
    conn = get_db()
    settings = conn.execute('SELECT * FROM settings WHERE id = 1').fetchone()
    services = conn.execute('SELECT * FROM services').fetchall()
    portfolio = conn.execute('SELECT * FROM portfolio').fetchall()
    leads = conn.execute('SELECT * FROM leads ORDER BY created_at DESC').fetchall()
    testimonials = conn.execute('SELECT * FROM testimonials').fetchall()
    team = conn.execute('SELECT * FROM team').fetchall()
    pricing = conn.execute('SELECT * FROM pricing').fetchall()
    users = conn.execute('SELECT * FROM users ORDER BY created_at').fetchall()
    conn.close()
    return render_template('admin_panel.html', settings=settings, services=services,
                           portfolio=portfolio, leads=leads, testimonials=testimonials,
                           team=team, pricing=pricing, users=users, current_user=current_user())

@app.route('/manage-site/update-settings', methods=['POST'])
@admin_required
def update_settings():
    company_name = request.form.get('company_name')
    hero_title = request.form.get('hero_title')
    hero_subtitle = request.form.get('hero_subtitle')
    contact_email = request.form.get('contact_email')
    contact_phone = request.form.get('contact_phone')
    google_ads_id = request.form.get('google_ads_id')
    conversion_label = request.form.get('conversion_label')

    conn = get_db()
    conn.execute('''UPDATE settings SET company_name=?, hero_title=?, hero_subtitle=?, contact_email=?, contact_phone=?, google_ads_id=?, conversion_label=? WHERE id=1''',
                 (company_name, hero_title, hero_subtitle, contact_email, contact_phone, google_ads_id, conversion_label))
    conn.commit()
    conn.close()
    flash('ওয়েবসাইট সেটিংস এবং Google Ads কোড সফলভাবে আপডেট হয়েছে!', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/manage-site/add-service', methods=['POST'])
@admin_required
def add_service():
    title = request.form.get('title')
    description = request.form.get('description')
    conn = get_db()
    conn.execute('INSERT INTO services (title, description) VALUES (?, ?)', (title, description))
    conn.commit()
    conn.close()
    flash('নতুন সার্ভিস যোগ করা হয়েছে!', 'success')
    return redirect(url_for('admin_panel') + '#section-services')

@app.route('/manage-site/delete-service/<int:id>')
@admin_required
def delete_service(id):
    conn = get_db()
    conn.execute('DELETE FROM services WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('সার্ভিসটি মুছে ফেলা হয়েছে।', 'success')
    return redirect(url_for('admin_panel') + '#section-services')

@app.route('/manage-site/add-portfolio', methods=['POST'])
@admin_required
def add_portfolio():
    title = request.form.get('title')
    category = request.form.get('category')
    description = request.form.get('description')
    result = request.form.get('result')
    conn = get_db()
    conn.execute('INSERT INTO portfolio (title, category, description, result) VALUES (?, ?, ?, ?)', (title, category, description, result))
    conn.commit()
    conn.close()
    flash('নতুন প্রজেক্ট পোর্টফোলিওতে যোগ করা হয়েছে!', 'success')
    return redirect(url_for('admin_panel') + '#section-portfolio')

@app.route('/manage-site/delete-portfolio/<int:id>')
@admin_required
def delete_portfolio(id):
    conn = get_db()
    conn.execute('DELETE FROM portfolio WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('প্রজেক্টটি মুছে ফেলা হয়েছে।', 'success')
    return redirect(url_for('admin_panel') + '#section-portfolio')

@app.route('/manage-site/add-testimonial', methods=['POST'])
@admin_required
def add_testimonial():
    conn = get_db()
    conn.execute('INSERT INTO testimonials (name, role, text, photo) VALUES (?, ?, ?, ?)',
                 (request.form.get('name'), request.form.get('role'),
                  request.form.get('text'), request.form.get('photo')))
    conn.commit()
    conn.close()
    flash('নতুন টেস্টিমোনিয়াল যোগ করা হয়েছে!', 'success')
    return redirect(url_for('admin_panel') + '#section-testimonials')

@app.route('/manage-site/delete-testimonial/<int:id>')
@admin_required
def delete_testimonial(id):
    conn = get_db()
    conn.execute('DELETE FROM testimonials WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('টেস্টিমোনিয়ালটি মুছে ফেলা হয়েছে।', 'success')
    return redirect(url_for('admin_panel') + '#section-testimonials')

@app.route('/manage-site/add-team', methods=['POST'])
@admin_required
def add_team():
    conn = get_db()
    conn.execute('INSERT INTO team (name, role, photo) VALUES (?, ?, ?)',
                 (request.form.get('name'), request.form.get('role'), request.form.get('photo')))
    conn.commit()
    conn.close()
    flash('নতুন টিম মেম্বার যোগ করা হয়েছে!', 'success')
    return redirect(url_for('admin_panel') + '#section-team')

@app.route('/manage-site/delete-team/<int:id>')
@admin_required
def delete_team(id):
    conn = get_db()
    conn.execute('DELETE FROM team WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('টিম মেম্বার মুছে ফেলা হয়েছে।', 'success')
    return redirect(url_for('admin_panel') + '#section-team')

@app.route('/manage-site/add-pricing', methods=['POST'])
@admin_required
def add_pricing():
    conn = get_db()
    conn.execute('INSERT INTO pricing (name, price, period, description, features, popular) VALUES (?, ?, ?, ?, ?, ?)',
                 (request.form.get('name'), request.form.get('price'), request.form.get('period'),
                  request.form.get('description'), request.form.get('features'),
                  1 if request.form.get('popular') else 0))
    conn.commit()
    conn.close()
    flash('নতুন প্রাইসিং প্ল্যান যোগ করা হয়েছে!', 'success')
    return redirect(url_for('admin_panel') + '#section-pricing')

@app.route('/manage-site/delete-pricing/<int:id>')
@admin_required
def delete_pricing(id):
    conn = get_db()
    conn.execute('DELETE FROM pricing WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('প্রাইসিং প্ল্যান মুছে ফেলা হয়েছে।', 'success')
    return redirect(url_for('admin_panel') + '#section-pricing')

@app.route('/manage-site/lead-status/<int:id>', methods=['POST'])
@admin_required
def lead_status(id):
    status = request.form.get('status', 'New')
    if status not in ('New', 'In Progress', 'Done'):
        status = 'New'
    conn = get_db()
    conn.execute('UPDATE leads SET status = ? WHERE id = ?', (status, id))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_panel') + '#section-messages')

# ---------------- ইউজার ম্যানেজমেন্ট (অ্যাডমিন) ----------------

@app.route('/manage-site/add-user', methods=['POST'])
@admin_required
def add_user():
    username = (request.form.get('username') or '').strip()
    email = (request.form.get('email') or '').strip()
    password = request.form.get('password') or ''
    role = request.form.get('role') or 'client'
    if role not in ('admin', 'client'):
        role = 'client'
    if not username or not password:
        flash('Username and password are required.', 'error')
        return redirect(url_for('admin_panel') + '#section-users')
    conn = get_db()
    exists = conn.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
    if exists:
        flash('Username already exists.', 'error')
    else:
        conn.execute('INSERT INTO users (username, password_hash, email, role) VALUES (?, ?, ?, ?)',
                     (username, generate_password_hash(password), email, role))
        conn.commit()
        flash('User created.', 'success')
    conn.close()
    return redirect(url_for('admin_panel') + '#section-users')

@app.route('/manage-site/delete-user/<int:id>')
@admin_required
def delete_user(id):
    user = current_user()
    if id == user['id']:
        flash('You cannot delete your own account.', 'error')
        return redirect(url_for('admin_panel') + '#section-users')
    conn = get_db()
    target = conn.execute('SELECT * FROM users WHERE id = ?', (id,)).fetchone()
    if target and target['role'] == 'admin':
        admins = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0]
        if admins <= 1:
            flash('Cannot delete the last admin.', 'error')
            conn.close()
            return redirect(url_for('admin_panel') + '#section-users')
    conn.execute('DELETE FROM users WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('User deleted.', 'success')
    return redirect(url_for('admin_panel') + '#section-users')

# ---------------- ক্লায়েন্ট প্যানেল ----------------

@app.route('/client')
@client_required
def client_panel():
    user = current_user()
    conn = get_db()
    my_leads = conn.execute('SELECT * FROM leads WHERE user_id = ? OR email = ? ORDER BY created_at DESC',
                            (user['id'], user['email'])).fetchall()
    conn.close()
    return render_template('client_panel.html', user=user, leads=my_leads)

@app.route('/client/new-request', methods=['POST'])
@client_required
def client_new_request():
    user = current_user()
    message = request.form.get('message')
    phone = request.form.get('phone')
    conn = get_db()
    conn.execute('INSERT INTO leads (name, email, phone, message, user_id) VALUES (?, ?, ?, ?, ?)',
                 (user['username'], user['email'], phone, message, user['id']))
    conn.commit()
    conn.close()
    flash('Your request has been sent. Piccoit will reply soon.', 'success')
    return redirect(url_for('client_panel') + '#section-inquiries')

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', debug=True)
