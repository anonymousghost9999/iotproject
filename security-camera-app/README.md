
# Security Camera Web Application

A Flask-based web application that simulates a security camera system with motion detection and notifications.

## Setup Instructions

1. Install the required Python packages:
```bash
pip install flask gunicorn email-validator flask-sqlalchemy requests
```

2. Run the application:
```bash
python main.py
```
Or using gunicorn:
```bash
gunicorn --bind 0.0.0.0:5000 main:app
```

3. Access the web interface at: http://localhost:5000

## Features
- Multiple security modes (Off, Low, High)
- Simulated motion detection
- Notification system (simulated SMS/calls)
- Manual capture functionality
- Real-time status updates

## Project Structure
- `main.py`: Main application code
- `templates/`: HTML templates
- `static/`: Static assets (CSS, JS, images)
