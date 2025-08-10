from flask import Flask, request, send_file, render_template, jsonify
import os
import logging
import random
from datetime import datetime
import requests
import json
from collections import deque
from ultralytics import YOLO
import cv2
import numpy as np
from twilio.rest import Client

yolo_model = YOLO("yolov8n.pt")

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "securitysystemsecret")

# Create images directory if it doesn't exist
os.makedirs('images', exist_ok=True)

# === Configuration ===
ESP32_IP = os.getenv('ESP32_IP', 'http://192.168.203.168')  # Replace with your ESP32 IP when available



# Activity Log
MAX_LOG_ENTRIES = 100
activity_log = deque(maxlen=MAX_LOG_ENTRIES)

def add_log_entry(action, details=None, level='info'):
    """Add an entry to the activity log."""
    entry = {
        'timestamp': datetime.now().isoformat(),
        'action': action,
        'details': details,
        'level': level  # 'info', 'warning', 'danger', 'success'
    }
    activity_log.appendleft(entry)
    # Also log to console
    log_message = f"{action}"
    if details:
        log_message += f": {details}"
    if level == 'warning':
        logger.warning(log_message)
    elif level == 'danger':
        logger.error(log_message)
    else:
        logger.info(log_message)

# Security Mode settings
SECURITY_MODES = {
    'off': {
        'active': False,
        'detection_threshold': 0.0,  # Ignored in OFF mode
        'notification': False,
        'color': 'secondary',
        'icon': 'power-off',
        'description': 'System inactive'
    },
    'low': {
        'active': True,
        'detection_threshold': 0.7,  # Higher threshold = less sensitive
        'notification': True,
        'color': 'warning',
        'icon': 'shield-alt',
        'description': 'Lower sensitivity'
    },
    'high': {
        'active': True,
        'detection_threshold': 0.4,  # Lower threshold = more sensitive
        'notification': True,
        'color': 'danger',
        'icon': 'shield-alt',
        'description': 'Maximum security'
    }
}

current_mode = 'off'
last_capture_time = None
last_detection_result = None

# Initialize activity log with system startup info
add_log_entry("System started", "Security system initialized", "success")
add_log_entry("Mode set", f"Initial security mode: {current_mode.upper()}", "info")

# Check if images directory has existing photos
try:
    image_count = len([f for f in os.listdir('images') if f.endswith('.jpg')])
    if image_count > 0:
        add_log_entry("Images found", f"Found {image_count} existing images", "info")
except:
    pass  # Images directory might be empty or not exist yet

def run_human_detection(img_data):
    """
    Human detection using YOLO
    Returns: (detected, confidence_score)
    """
    try:
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        results = yolo_model(img)[0]

        max_confidence = 0.0
        person_detected = False

        for box in results.boxes:
            class_id = int(box.cls[0])
            class_name = yolo_model.names[class_id]
            conf = float(box.conf[0])
            logger.debug(f"🔍 Detected: {class_name} ({conf:.2f})")

            if class_name.lower() == "person":
                person_detected = True
                if conf > max_confidence:
                    max_confidence = conf

        if person_detected:
            return (True, max_confidence)
    except Exception as e:
        logger.error(f"❌ YOLO detection failed: {e}")
    return (False, 0.0)
def make_call():
    TWILIO_SID = os.getenv('TWILIO_SID', 'AC5b5f3d1a40bd58a1e49520488289b2e5')
    TWILIO_AUTH = os.getenv('TWILIO_AUTH', '05a5285aaac479a8037d08da4a81bb3f')
    TWILIO_FROM = os.getenv('TWILIO_FROM', '+19472214275')
    TWILIO_TO = os.getenv('TWILIO_TO', '+919849233901')
    try:
        client = Client(TWILIO_SID, TWILIO_AUTH)
        client.calls.create(
            url='http://demo.twilio.com/docs/voice.xml',
            to=TWILIO_TO,
            from_=TWILIO_FROM
        )
        print("📞 Call initiated.")
    except Exception as e:
        print("❌ Failed to make call:", e)

def send_sms(message):
    TWILIO_SID = os.getenv('TWILIO_SID', 'AC5b5f3d1a40bd58a1e49520488289b2e5')
    TWILIO_AUTH = os.getenv('TWILIO_AUTH', '05a5285aaac479a8037d08da4a81bb3f')
    TWILIO_FROM = os.getenv('TWILIO_FROM', '+19472214275')
    TWILIO_TO = os.getenv('TWILIO_TO', '+919849233901')
    """Simulate sending SMS for demo purposes."""
    client = Client(TWILIO_SID, TWILIO_AUTH)

    message = client.messages.create(
        body="🚨 Alert: Human detected on your property!",
        from_=TWILIO_FROM,
        to=TWILIO_TO
    )

    print(f"✅ Message sent. SID: {message.sid}")

# === Routes ===
@app.route('/')
def dashboard():
    mode_info = SECURITY_MODES[current_mode]
    
    # Check if latest.jpg exists and get its timestamp
    image_exists = os.path.exists("latest.jpg")
    image_timestamp = None
    
    if image_exists and last_capture_time:
        image_timestamp = last_capture_time.strftime('%Y-%m-%d %H:%M:%S')
    
    # Get recent activity logs for display
    recent_logs = list(activity_log)[:10]  # Up to 10 most recent logs
    
    return render_template(
        'index.html',
        current_mode=current_mode,
        mode_info=mode_info,
        security_modes=SECURITY_MODES,
        image_exists=image_exists,
        image_timestamp=image_timestamp,
        detection_result=last_detection_result,
        activity_log=recent_logs
    )

@app.route('/manual', methods=['POST'])
def manual_capture():
    global last_capture_time, last_detection_result
    
    # Log manual capture
    add_log_entry("Manual capture", "User initiated camera capture", "info")
    
    # Trigger the ESP32 to capture
    try:
        response = requests.get(f'{ESP32_IP}/manual-capture')
        logger.info(f"Triggered ESP32: {response.text}")
    except Exception as e:
        add_log_entry("ESP trigger error", str(e), "danger")
        return jsonify({'status': 'error', 'message': 'Failed to trigger ESP32'}), 500
    
    # Save timestamp and a copy of the image
    last_capture_time = datetime.now()
    timestamp_str = last_capture_time.strftime('%Y%m%d_%H%M%S')
    
    try:
        # Make a copy with timestamp for history
        image_data = open("latest.jpg", "rb").read()
        filename = f"images/manual_{timestamp_str}.jpg"
        with open(filename, "wb") as f:
            f.write(image_data)
        add_log_entry("Image archived", f"Saved as {filename}", "success")
    except Exception as e:
        add_log_entry("Archive error", str(e), "warning")
        image_data = None
    
    # Simulate detection if system is on
    if image_data and current_mode != 'off':
        human_detected, confidence = run_human_detection(image_data)
        threshold = SECURITY_MODES[current_mode]['detection_threshold']
        triggered = human_detected and confidence >= threshold
        
        last_detection_result = {
            'detected': human_detected,
            'confidence': round(confidence, 2),
            'threshold': threshold,
            'triggered': triggered,
            'mode': current_mode,
            'filename': filename,
            'timestamp': timestamp_str
        }
        
        if human_detected:
            if triggered:
                add_log_entry("Person detected", f"Confidence: {confidence:.2f}, Alert triggered!", "danger")
                
                if current_mode == 'high':
                    call_success = make_call()
                    if call_success:
                        add_log_entry("Call initiated", "Emergency call placed", "danger")
                    else:
                        add_log_entry("Call failed", "Could not place emergency call", "danger")
                else:
                    sms_message = f"Security Alert: Motion detected at {timestamp_str} with {confidence:.2f} confidence."
                    sms_success = send_sms(sms_message)
                    if sms_success:
                        add_log_entry("SMS sent", sms_message, "warning")
                    else:
                        add_log_entry("SMS failed", "Could not send alert message", "danger")
            else:
                add_log_entry("Person detected", f"Confidence: {confidence:.2f}, Below threshold ({threshold})", "warning")
        else:
            add_log_entry("No detection", "Area is clear", "success")
    else:
        # System is off or no image_data
        last_detection_result = {
            'detected': False,
            'confidence': 0,
            'threshold': 0 if not image_data else SECURITY_MODES[current_mode]['detection_threshold'],
            'triggered': False,
            'mode': current_mode,
            'filename': None if not image_data else filename,
            'timestamp': timestamp_str
        }
        if current_mode == 'off':
            add_log_entry("Detection skipped", "System is inactive", "warning")
    
    return jsonify({
        'status': 'success',
        'message': 'Manual capture triggered on ESP32. Image will be processed upon upload.',
        'detection_result': last_detection_result
    })

@app.route('/upload', methods=['POST'])
def upload_image():
    global current_mode, last_capture_time, last_detection_result
    
    content_type = request.headers.get('Content-Type', '')
    content_length = request.headers.get('Content-Length', '0')
    remote_addr = request.remote_addr
    
    add_log_entry("Image upload", f"From {remote_addr}, size {content_length} bytes", "info")
    
    # Get the image data
    image_data = request.get_data()
    if not image_data:
        add_log_entry("Upload failed", "No image data received", "danger")
        return 'No image data received', 400
    
    last_capture_time = datetime.now()
    timestamp_str = last_capture_time.strftime('%Y%m%d_%H%M%S')
    
    # Save latest.jpg
    try:
        with open("latest.jpg", "wb") as f:
            f.write(image_data)
        filename = f"images/capture_{timestamp_str}.jpg"
        with open(filename, "wb") as f:
            f.write(image_data)
        add_log_entry("Image saved", f"Saved as {filename}", "success")
    except Exception as e:
        add_log_entry("Save error", str(e), "danger")
        return f'Error saving image: {str(e)}', 500
    
    mode_settings = SECURITY_MODES[current_mode]
    
    # Skip detection if system is off
    if not mode_settings['active']:
        last_detection_result = {
            'detected': False,
            'confidence': 0,
            'threshold': mode_settings['detection_threshold'],
            'triggered': False,
            'mode': current_mode,
            'filename': filename,
            'timestamp': timestamp_str
        }
        add_log_entry("Detection skipped", "System is inactive", "warning")
        return 'System inactive, image saved'
    
    # Run detection
    human_detected, confidence = run_human_detection(image_data)
    threshold = mode_settings['detection_threshold']
    triggered = human_detected and confidence >= threshold
    
    last_detection_result = {
        'detected': human_detected,
        'confidence': round(confidence, 2),
        'threshold': threshold,
        'triggered': triggered,
        'mode': current_mode,
        'filename': filename,
        'timestamp': timestamp_str
    }
    
    if human_detected:
        if triggered:
            add_log_entry("Person detected", f"Confidence: {confidence:.2f}, Alert triggered!", "danger")
            if current_mode == 'high':
                call_success = make_call()
                if call_success:
                    add_log_entry("Call initiated", "Emergency call placed", "danger")
                else:
                    add_log_entry("Call failed", "Could not place emergency call", "danger")
            else:
                sms_message = f"Security Alert: Motion detected at {timestamp_str} with {confidence:.2f} confidence."
                sms_success = send_sms(sms_message)
                if sms_success:
                    add_log_entry("SMS sent", sms_message, "warning")
                else:
                    add_log_entry("SMS failed", "Could not send alert message", "danger")
        else:
            add_log_entry("Person detected", f"Confidence: {confidence:.2f}, Below threshold ({threshold})", "warning")
    else:
        add_log_entry("No detection", "Area is clear", "success")
    
    return 'Image processed successfully'



@app.route('/latest.jpg')
def get_latest_image():
    try:
        return send_file("latest.jpg", mimetype='image/jpeg')
    except:
        return '', 404

@app.route('/mode', methods=['POST'])
def switch_mode():
    global current_mode
    data = request.get_json()
    mode = data.get('mode')
    old_mode = current_mode
    
    if mode in SECURITY_MODES:
        current_mode = mode
        if old_mode != mode:
            add_log_entry(
                "Mode changed",
                f"Security mode changed from {old_mode.upper()} to {mode.upper()}",
                "warning" if mode in ['high', 'low'] else "info"
            )
        
        return jsonify({
            'status': 'success',
            'mode': current_mode,
            'mode_info': SECURITY_MODES[current_mode]
        })
    add_log_entry("Invalid mode", f"Attempted to set invalid mode: {mode}", "danger")
    return jsonify({'status': 'error', 'message': 'Invalid mode'}), 400

@app.route('/status')
def get_status():
    return jsonify({
        'mode': current_mode,
        'mode_info': SECURITY_MODES[current_mode],
        'detection_result': last_detection_result,
        'last_capture': last_capture_time.isoformat() if last_capture_time else None
    })

@app.route('/esp-config')
def esp_config():
    """Endpoint providing config for ESP32 camera."""
    host_url = request.host_url.rstrip('/')
    logger.info(f"ESP requesting config, server URL: {host_url}")
    return jsonify({
        'server_url': f"{host_url}/upload",
        'interval': 5000,  # ms between captures
        'mode': current_mode,
        'active': SECURITY_MODES[current_mode]['active']
    })

@app.route('/esp-test', methods=['GET'])
def esp_test():
    """Test endpoint for ESP32 connectivity."""
    remote_addr = request.remote_addr
    logger.info(f"ESP32 test ping received from {remote_addr}")
    return jsonify({
        'status': 'success',
        'message': 'ESP32 connected successfully',
        'server_time': datetime.now().isoformat()
    })

@app.route('/esp-setup')
def esp_setup():
    """Instructions for setting up the ESP32 camera."""
    return render_template('esp_setup.html')

@app.route('/logs')
def view_logs():
    """View activity logs."""
    return render_template('logs.html', logs=list(activity_log))

@app.route('/api/logs')
def api_logs():
    """API endpoint to get logs in JSON format."""
    return jsonify(list(activity_log))

@app.route('/api/photos')
def api_photos():
    """Get list of saved photos."""
    try:
        photos = []
        for filename in os.listdir('images'):
            if filename.endswith('.jpg'):
                file_path = os.path.join('images', filename)
                photo_time = os.path.getmtime(file_path)
                photos.append({
                    'filename': filename,
                    'path': file_path,
                    'url': f'/images/{filename}',
                    'timestamp': datetime.fromtimestamp(photo_time).isoformat(),
                    'size': os.path.getsize(file_path)
                })
        # Sort by timestamp descending
        photos.sort(key=lambda x: x['timestamp'], reverse=True)
        return jsonify(photos)
    except Exception as e:
        logger.error(f"Error getting photo list: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/photos')
def view_photos():
    """View saved photos."""
    return render_template('photos.html')

@app.route('/images/<path:filename>')
def serve_image(filename):
    """Serve images from the images directory."""
    return send_file(os.path.join('images', filename), mimetype='image/jpeg')

# === Run Server ===
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)