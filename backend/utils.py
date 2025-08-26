import qrcode
import io
import base64
from geopy.distance import geodesic
import threading

def generate_qr_code(data):
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill='black', back_color='white')
    buffer = io.BytesIO()
    img.save(buffer)
    img_str = base64.b64encode(buffer.getvalue()).decode()
    return img_str

def is_within_geofence(user_location, center_location, radius_km):
    distance = geodesic(user_location, center_location).km
    return distance <= radius_km

def send_alert(user_email, message):
    print(f"Alert sent to {user_email}: {message}")
    # Implement actual SMS/email API integration here

def async_send_alert(user_email, message):
    threading.Thread(target=send_alert, args=(user_email, message)).start()
