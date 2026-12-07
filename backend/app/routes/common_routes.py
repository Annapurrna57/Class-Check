from flask import Blueprint, jsonify
from app.utils.timezone import get_now_ist, format_ist_datetime

common_bp = Blueprint('common', __name__)

AVAILABLE_CLASSES = ["CSE", "ECE", "EEE", "CSM"]
AVAILABLE_SECTIONS = ["1", "2", "3", "4"]

@common_bp.route('/health', methods=['GET'])
def health_check():
    now_ist = get_now_ist()
    return jsonify({
        'status': 'healthy',
        'server_time_ist': format_ist_datetime(now_ist),
        'service': 'ClassCheck API'
    }), 200

@common_bp.route('/classes', methods=['GET'])
def get_available_classes():
    # Return standardized list of academic classes and sections
    return jsonify({
        'classes': AVAILABLE_CLASSES,
        'sections': AVAILABLE_SECTIONS,
        'class_sections': [
            {'class_name': c, 'sections': AVAILABLE_SECTIONS} for c in AVAILABLE_CLASSES
        ]
    }), 200
