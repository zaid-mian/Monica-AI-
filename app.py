# app.py - Complete Elder Care System Backend
from flask import Flask, jsonify, request
import threading
import time
import json
import os

# Import your existing modules
from voice_assistant import MonicaEnhanced
from fall_detection import ImprovedElderCareSystem
from activity_tracking import MonicaActivityTracker
from emergency_alerts import EmergencyAlerts

app = Flask(__name__)

# Global instances
voice_assistant = None
fall_detector = None
activity_tracker = MonicaActivityTracker()
emergency_alerts = EmergencyAlerts()

# System status
system_status = {
    'voice_assistant': 'stopped',
    'fall_detection': 'stopped',
    'activity_tracking': 'active',
    'emergency_alerts': 'ready',
    'last_fall_alert': None,
    'last_emergency': None
}


@app.route('/')
def index():
    return jsonify({
        'message': 'Elder Care System API',
        'endpoints': {
            '/status': 'Get system status',
            '/start_voice_assistant': 'Start voice assistant',
            '/stop_voice_assistant': 'Stop voice assistant',
            '/start_fall_detection': 'Start fall detection',
            '/stop_fall_detection': 'Stop fall detection',
            '/activity_summary': 'Get daily activity summary',
            '/weekly_report': 'Get weekly health report',
            '/emergency_call/<contact>': 'Make emergency call',
            '/full_emergency': 'Trigger full emergency alert',
            '/system_health': 'Get system health status'
        }
    })


@app.route('/status')
def get_status():
    return jsonify(system_status)


@app.route('/start_voice_assistant', methods=['POST'])
def start_voice_assistant():
    global voice_assistant
    try:
        if voice_assistant is None or not voice_assistant.is_listening:
            voice_assistant = MonicaEnhanced()
            threading.Thread(target=voice_assistant.run, daemon=True).start()
            system_status['voice_assistant'] = 'running'
            return jsonify({'status': 'success', 'message': 'Voice assistant started'})
        return jsonify({'status': 'error', 'message': 'Voice assistant already running'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})


@app.route('/stop_voice_assistant', methods=['POST'])
def stop_voice_assistant():
    global voice_assistant
    try:
        if voice_assistant and voice_assistant.is_listening:
            voice_assistant.is_listening = False
            voice_assistant = None
            system_status['voice_assistant'] = 'stopped'
            return jsonify({'status': 'success', 'message': 'Voice assistant stopped'})
        return jsonify({'status': 'error', 'message': 'Voice assistant not running'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})


@app.route('/start_fall_detection', methods=['POST'])
def start_fall_detection():
    global fall_detector
    try:
        if fall_detector is None:
            fall_detector = ImprovedElderCareSystem()
            threading.Thread(target=fall_detector.start_enhanced_monitoring, daemon=True).start()
            system_status['fall_detection'] = 'running'
            return jsonify({'status': 'success', 'message': 'Fall detection started'})
        return jsonify({'status': 'error', 'message': 'Fall detection already running'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})


@app.route('/stop_fall_detection', methods=['POST'])
def stop_fall_detection():
    global fall_detector
    try:
        if fall_detector:
            fall_detector.shutdown()
            fall_detector = None
        system_status['fall_detection'] = 'stopped'
        return jsonify({'status': 'success', 'message': 'Fall detection stopped'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})


@app.route('/activity_summary')
def get_activity_summary():
    try:
        summary = activity_tracker.get_daily_summary()
        return jsonify({'status': 'success', 'data': summary})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})


@app.route('/weekly_report')
def get_weekly_report():
    try:
        report = activity_tracker.generate_weekly_report()
        return jsonify({'status': 'success', 'data': report})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})


@app.route('/emergency_call/<contact>', methods=['POST'])
def emergency_call(contact):
    try:
        success = emergency_alerts.make_emergency_call(contact, "WEB_EMERGENCY",
                                                       "Emergency triggered from web interface")
        if success:
            system_status['last_emergency'] = time.time()
            return jsonify({'status': 'success', 'message': f'Emergency call to {contact} initiated'})
        else:
            return jsonify({'status': 'error', 'message': f'Failed to call {contact}'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})


@app.route('/full_emergency', methods=['POST'])
def full_emergency():
    try:
        emergency_alerts.trigger_full_alert("MANUAL_EMERGENCY", "Manual emergency triggered from web interface")
        system_status['last_emergency'] = time.time()
        return jsonify({'status': 'success', 'message': 'Full emergency alert triggered - emails sent and calls made'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})


@app.route('/system_health')
def system_health():
    health_data = {
        'voice_assistant': system_status['voice_assistant'],
        'fall_detection': system_status['fall_detection'],
        'activity_tracking': system_status['activity_tracking'],
        'emergency_alerts': system_status['emergency_alerts'],
        'last_fall_alert': system_status['last_fall_alert'],
        'last_emergency': system_status['last_emergency'],
        'timestamp': time.time()
    }
    return jsonify({'status': 'success', 'data': health_data})


# Webhook for fall detection alerts
@app.route('/fall_alert', methods=['POST'])
def fall_alert():
    data = request.json
    system_status['last_fall_alert'] = time.time()

    # Log the fall alert
    print(f"🚨 FALL ALERT RECEIVED: {data}")

    return jsonify({'status': 'success', 'message': 'Fall alert received'})


# Test endpoint to check if all modules are working
@app.route('/test_system')
def test_system():
    test_results = {
        'voice_assistant': 'MonicaEnhanced' in globals(),
        'fall_detection': 'ImprovedElderCareSystem' in globals(),
        'activity_tracking': 'MonicaActivityTracker' in globals(),
        'emergency_alerts': 'EmergencyAlerts' in globals(),
        'all_modules_loaded': all([
            'MonicaEnhanced' in globals(),
            'ImprovedElderCareSystem' in globals(),
            'MonicaActivityTracker' in globals(),
            'EmergencyAlerts' in globals()
        ])
    }
    return jsonify({'status': 'success', 'data': test_results})



if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)