from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_cors import CORS
from pymongo import MongoClient
import qrcode
import io
import base64
from datetime import datetime
from geopy.distance import geodesic
import threading

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'
CORS(app)

# MongoDB setup
client = MongoClient('mongodb://localhost:27017/')
db = client['attendance_db']
users_col = db['users']
attendance_col = db['attendance']

# Constants
GEOFENCE_CENTER = (40.7128, -74.0060)  # Example: New York City coords
GEOFENCE_RADIUS_KM = 0.5  # 500 meters

# Helper: Generate QR code for a user
def generate_qr_code(data):
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill='black', back_color='white')
    buffer = io.BytesIO()
    img.save(buffer)
    img_str = base64.b64encode(buffer.getvalue()).decode()
    return img_str

# Helper: Send real-time alert (mock function, extend with APIs)
def send_alert(user_email, message):
    print(f"Alert sent to {user_email}: {message}")

# Home/Login page
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        username = request.form['username']
        user = users_col.find_one({'username': username})
        if user:
            session['user'] = user['username']
            session['role'] = user['role']
            return redirect(url_for('dashboard'))
        else:
            return render_template('index.html', error="User not found")
    return render_template('index.html')

# Dashboard
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('index'))
    user = users_col.find_one({'username': session['user']})
    qr_code_img = generate_qr_code(session['user'])
    return render_template('dashboard.html', user=user, qr_code=qr_code_img)

# Attendance marking
@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data = request.json
    username = session['user']

    latitude = data.get('latitude')
    longitude = data.get('longitude')
    qr_data = data.get('qr_data')

    # Validate QR data
    if qr_data != username:
        return jsonify({'error': 'Invalid QR Code'}), 400

    # Validate geofencing
    user_location = (latitude, longitude)
    distance = geodesic(user_location, GEOFENCE_CENTER).km
    if distance > GEOFENCE_RADIUS_KM:
        return jsonify({'error': 'Outside allowed area'}), 403

    # Save attendance record
    attendance_record = {
        'username': username,
        'date': datetime.utcnow().strftime('%Y-%m-%d'),
        'timestamp': datetime.utcnow(),
        'location': {'lat': latitude, 'lng': longitude},
        'status': 'Present'
    }
    attendance_col.insert_one(attendance_record)

    # Send alert asynchronously
    user = users_col.find_one({'username': username})
    threading.Thread(target=send_alert, args=(user['email'], f"Attendance marked for {username}")).start()

    return jsonify({'message': 'Attendance marked successfully'}), 200

# Reports (admin only)
@app.route('/reports')
def reports():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('index'))

    records = list(attendance_col.find().sort('timestamp', -1))
    return render_template('reports.html', records=records)

# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
