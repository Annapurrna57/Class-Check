import os
from pathlib import Path
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from app.config import Config, BASE_DIR
from app.database import db_session, init_db

def create_app(config_class=Config):
    frontend_dist = (BASE_DIR.parent / 'frontend' / 'dist').resolve()
    
    if frontend_dist.exists():
        app = Flask(__name__, static_folder=str(frontend_dist), static_url_path='')
    else:
        app = Flask(__name__)

    app.config.from_object(config_class)

    # Enable CORS for frontend requests (development port 5173 or other hosts)
    CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)

    # Initialize Database and folders
    init_db()

    # Register blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.student_routes import student_bp
    from app.routes.professor_routes import professor_bp
    from app.routes.common_routes import common_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(student_bp, url_prefix='/api/student')
    app.register_blueprint(professor_bp, url_prefix='/api/professor')
    app.register_blueprint(common_bp, url_prefix='/api/common')

    @app.teardown_appcontext
    def shutdown_session(exception=None):
        db_session.remove()

    @app.errorhandler(413)
    def request_entity_too_large(error):
        return jsonify({'error': 'File is too large. Maximum allowed file size is 16MB.'}), 413

    # Serve compiled frontend when accessed through Flask
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_frontend(path):
        if path.startswith('api/'):
            return jsonify({'error': 'API endpoint not found'}), 404
        if frontend_dist.exists():
            target = frontend_dist / path
            if path and target.exists() and target.is_file():
                return send_from_directory(str(frontend_dist), path)
            index_path = frontend_dist / 'index.html'
            if index_path.exists():
                return send_from_directory(str(frontend_dist), 'index.html')
        return jsonify({
            'message': 'ClassCheck Backend API is live.',
            'status': 'healthy',
            'frontend': 'Run `npm run dev` in frontend directory or `npm run build` to package frontend.'
        })

    return app
