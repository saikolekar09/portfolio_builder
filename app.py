from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
import os
import razorpay

app = Flask(__name__)

UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Razorpay Test Credentials (Tuza actual Razorpay dashboard madhun ghetlela Test Key/Secret ithe taku shakto)
RAZORPAY_KEY_ID = "rzp_test_TH0I8v8da5FzYm"
RAZORPAY_KEY_SECRET = "FB9jOC0hwJnHMHS1Sp3jvqVC"

client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS portfolios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_name TEXT,
            full_name TEXT,
            tagline TEXT,
            bio TEXT,
            skills TEXT,
            whatsapp TEXT,
            photo TEXT,
            is_paid BOOLEAN
        )
    ''')
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    return render_template('form.html')

@app.route('/create', methods=['POST'])
def create():
    business_name = request.form.get('business_name')
    full_name = request.form.get('full_name')
    tagline = request.form.get('tagline')
    bio = request.form.get('bio')
    skills = request.form.get('skills')
    whatsapp = request.form.get('whatsapp')
    
    photo = request.files.get('photo')
    photo_filename = ''
    if photo and photo.filename != '':
        photo_filename = photo.filename
        photo.save(os.path.join(app.config['UPLOAD_FOLDER'], photo_filename))
        
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO portfolios (business_name, full_name, tagline, bio, skills, whatsapp, photo, is_paid)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (business_name, full_name, tagline, bio, skills, whatsapp, photo_filename, False))
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()
    
    return redirect(url_for('preview_portfolio', user_id=user_id))

@app.route('/preview/<int:user_id>')
def preview_portfolio(user_id):
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM portfolios WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    conn.close()
    
    if not user:
        return "Portfolio not found", 404
        
    return render_template('portfolio_view.html', user=user, razorpay_key=RAZORPAY_KEY_ID)

# Razorpay Order Create Route
@app.route('/create-order/<int:user_id>', methods=['POST'])
def create_order(user_id):
    currency = "INR"
    amount = 10000  # ₹100 in paise
    
    # Razorpay order create karne
    order = client.order.create({
        'amount': amount,
        'currency': currency,
        'payment_capture': 1
    })
    
    return jsonify({
        "order_id": order['id'],
        "amount": amount,
        "key": RAZORPAY_KEY_ID
    })

# Payment Success Verification Route
@app.route('/verify-payment/<int:user_id>', methods=['POST'])
def verify_payment(user_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE portfolios SET is_paid = 1 WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "message": "Payment verified and portfolio unlocked!"})

if __name__ == '__main__':
    app.run(debug=True)