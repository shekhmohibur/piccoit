import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash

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
    
    # সার্ভিস লিস্ট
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
    
    # কন্টাক্ট ফর্ম লিডস (Google Ads থেকে আসা ক্লায়েন্টদের তথ্য)
    c.execute('''CREATE TABLE IF NOT EXISTS leads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        phone TEXT,
        message TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # ডিফল্ট ডেটা ইনসার্ট (যদি খালি থাকে)
    c.execute('SELECT COUNT(*) FROM settings')
    if c.fetchone()[0] == 0:
        c.execute('''INSERT INTO settings (id, company_name, hero_title, hero_subtitle, contact_email, contact_phone, google_ads_id, conversion_label)
                     VALUES (1, 'Piccoit', 'We build websites that bring customers to your business.', 'Piccoit is a small web development team in Dhaka. We build fast websites, online shops and Google Ads campaigns for Bangladeshi businesses, and we pick up the phone when you call.', 'info@piccoit.com', '+880 1700-000000', 'AW-XXXXXXXXX', 'YYYYYYYYYYYYY')''')
        
        c.execute("INSERT INTO services (title, description) VALUES ('Custom Web Development', 'Fast, secure, and SEO-friendly web applications using Python, React, and modern stacks.')")
        c.execute("INSERT INTO services (title, description) VALUES ('Mobile App Development', 'Cross-platform iOS and Android apps tailored for your business growth.')")
        c.execute("INSERT INTO services (title, description) VALUES ('Digital Marketing & SEO', 'Data-driven Google Ads and SEO campaigns to maximize your ROI.')")

    # পোর্টফোলিও ডিফল্ট ডেটা (যদি খালি থাকে)
    c.execute('SELECT COUNT(*) FROM portfolio')
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO portfolio (title, category, description, result) VALUES ('Dhaka Fashion Store', 'E-commerce Website', 'Complete online store with payment gateway, product management and order tracking.', '+180% online sales')")
        c.execute("INSERT INTO portfolio (title, category, description, result) VALUES ('FoodBuzz Delivery App', 'Mobile App', 'Food ordering app for iOS and Android with live tracking and bKash payment.', '50k+ downloads')")
        c.execute("INSERT INTO portfolio (title, category, description, result) VALUES ('GreenLeaf Agro Ltd', 'Corporate Website', 'Modern multilingual corporate site for an agro exporter with product catalogue.', '3x more inquiries')")
        c.execute("INSERT INTO portfolio (title, category, description, result) VALUES ('StyleMart BD', 'Google Ads & SEO', 'Full-funnel Google Ads and SEO campaign for a fashion brand in Dhaka.', '4.2x return on ad spend')")
        c.execute("INSERT INTO portfolio (title, category, description, result) VALUES ('KnitTex Inventory', 'Web Application', 'Stock, billing and gate-pass system for a garments factory.', '60% faster billing')")
        c.execute("INSERT INTO portfolio (title, category, description, result) VALUES ('EduCare School Portal', 'Management Software', 'Admission, fees, attendance and results portal for schools.', '12 schools onboard')")

    conn.commit()
    conn.close()

# কাস্টম অ্যাডমিন লগইন প্রোটেকশন
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# ---------------- পাবলিক রাউটস ----------------

@app.route('/')
def index():
    conn = get_db()
    settings = conn.execute('SELECT * FROM settings WHERE id = 1').fetchone()
    services = conn.execute('SELECT * FROM services').fetchall()
    portfolio = conn.execute('SELECT * FROM portfolio').fetchall()
    conn.close()
    return render_template('index.html', settings=settings, services=services, portfolio=portfolio)

@app.route('/contact', methods=['POST'])
def contact():
    name = request.form.get('name')
    email = request.form.get('email')
    phone = request.form.get('phone')
    message = request.form.get('message')
    
    conn = get_db()
    conn.execute('INSERT INTO leads (name, email, phone, message) VALUES (?, ?, ?, ?)',
                 (name, email, phone, message))
    conn.commit()
    conn.close()
    
    # Google Ads Conversion ট্র্যাক করার জন্য ফ্ল্যাশ মেসেজ বা সেশন ফ্ল্যাগ
    session['lead_submitted'] = True
    flash('Thank you! Your message has been received. Our team will contact you within 24 hours.', 'success')
    return redirect(url_for('index') + '#contact')

# ---------------- কাস্টম অ্যাডমিন প্যানেল রাউটস ----------------

@app.route('/manage-site/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        # প্রোডাকশনে werkzeug.security দিয়ে পাসওয়ার্ড হ্যাশ করে রাখবেন
        if username == 'admin' and password == 'admin123':
            session['admin_logged_in'] = True
            return redirect(url_for('admin_panel'))
        else:
            flash('ভুল ইউজারনেম বা পাসওয়ার্ড!', 'error')
    return render_template('login.html')

@app.route('/manage-site/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login'))

@app.route('/manage-site')
@login_required
def admin_panel():
    conn = get_db()
    settings = conn.execute('SELECT * FROM settings WHERE id = 1').fetchone()
    services = conn.execute('SELECT * FROM services').fetchall()
    portfolio = conn.execute('SELECT * FROM portfolio').fetchall()
    leads = conn.execute('SELECT * FROM leads ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template('admin_panel.html', settings=settings, services=services, portfolio=portfolio, leads=leads)

@app.route('/manage-site/update-settings', methods=['POST'])
@login_required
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
    flash('ওয়েবসাইট সেটিংস এবং Google Ads কোড সফলভাবে আপডেট হয়েছে!', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/manage-site/add-service', methods=['POST'])
@login_required
def add_service():
    title = request.form.get('title')
    description = request.form.get('description')
    conn = get_db()
    conn.execute('INSERT INTO services (title, description) VALUES (?, ?)', (title, description))
    conn.commit()
    conn.close()
    flash('নতুন সার্ভিস যোগ করা হয়েছে!', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/manage-site/delete-service/<int:id>')
@login_required
def delete_service(id):
    conn = get_db()
    conn.execute('DELETE FROM services WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('সার্ভিসটি মুছে ফেলা হয়েছে।', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/manage-site/add-portfolio', methods=['POST'])
@login_required
def add_portfolio():
    title = request.form.get('title')
    category = request.form.get('category')
    description = request.form.get('description')
    result = request.form.get('result')
    conn = get_db()
    conn.execute('INSERT INTO portfolio (title, category, description, result) VALUES (?, ?, ?, ?)', (title, category, description, result))
    conn.commit()
    conn.close()
    flash('নতুন প্রজেক্ট পোর্টফোলিওতে যোগ করা হয়েছে!', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/manage-site/delete-portfolio/<int:id>')
@login_required
def delete_portfolio(id):
    conn = get_db()
    conn.execute('DELETE FROM portfolio WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('প্রজেক্টটি মুছে ফেলা হয়েছে।', 'success')
    return redirect(url_for('admin_panel'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
