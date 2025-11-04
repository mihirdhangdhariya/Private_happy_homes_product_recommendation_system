# Flask Application Factory
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_socketio import SocketIO
from flask_caching import Cache
import logging
import os

# Initialize extensions
db = SQLAlchemy()
jwt = JWTManager()
cors = CORS()
socketio = SocketIO()
cache = Cache()

def create_app(config_name='default'):
    """Application factory pattern"""
    
    app = Flask(__name__)
    
    # Load configuration
    from app.config import config
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000", "http://localhost:3001"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    socketio.init_app(app, cors_allowed_origins="*", async_mode='threading')
    cache.init_app(app)
    
    # Configure logging
    configure_logging(app)
    
    # Register blueprints
    register_blueprints(app)
    
    # Register error handlers
    register_error_handlers(app)
    
    # Register SocketIO events
    register_socketio_events(app)
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    return app

def configure_logging(app):
    """Configure application logging"""
    if not app.debug and not app.testing:
        if app.config.get('LOG_FILE'):
            file_handler = logging.FileHandler(app.config['LOG_FILE'])
            file_handler.setFormatter(logging.Formatter(
                '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
            ))
            file_handler.setLevel(logging.INFO)
            app.logger.addHandler(file_handler)
        
        app.logger.setLevel(logging.INFO)
        app.logger.info('Happy Homes application startup')

def register_blueprints(app):
    """Register Flask blueprints"""
    
    # Import blueprints
    from app.api.routes.products import products_bp
    from app.api.routes.inventory import inventory_bp
    from app.api.routes.analytics import analytics_bp
    from app.api.routes.auth import auth_bp
    
    # Register blueprints with URL prefixes
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(products_bp, url_prefix='/api/products')
    app.register_blueprint(inventory_bp, url_prefix='/api/inventory')
    app.register_blueprint(analytics_bp, url_prefix='/api/analytics')

def register_error_handlers(app):
    """Register error handlers"""
    
    @app.errorhandler(404)
    def not_found_error(error):
        return {'error': 'Resource not found'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return {'error': 'Internal server error'}, 500
    
    @app.errorhandler(400)
    def bad_request_error(error):
        return {'error': 'Bad request'}, 400
    
    @app.errorhandler(401)
    def unauthorized_error(error):
        return {'error': 'Unauthorized'}, 401
    
    @app.errorhandler(403)
    def forbidden_error(error):
        return {'error': 'Forbidden'}, 403

def register_socketio_events(app):
    """Register SocketIO events for real-time updates"""
    
    @socketio.on('connect')
    def handle_connect():
        app.logger.info('Client connected to SocketIO')
    
    @socketio.on('disconnect')
    def handle_disconnect():
        app.logger.info('Client disconnected from SocketIO')
    
    @socketio.on('join_room')
    def handle_join_room(data):
        """Join a specific room for targeted updates"""
        from flask_socketio import join_room
        room = data.get('room')
        if room:
            join_room(room)
            app.logger.info(f'Client joined room: {room}')
    
    @socketio.on('leave_room')
    def handle_leave_room(data):
        """Leave a specific room"""
        from flask_socketio import leave_room
        room = data.get('room')
        if room:
            leave_room(room)
            app.logger.info(f'Client left room: {room}')

# Utility functions for real-time notifications
def emit_inventory_update(product_id, stock_data):
    """Emit inventory update to connected clients"""
    socketio.emit('inventory_update', {
        'product_id': product_id,
        'stock_data': stock_data,
        'timestamp': datetime.utcnow().isoformat()
    }, room='inventory')

def emit_recommendation_update(recommendations):
    """Emit new recommendations to connected clients"""
    socketio.emit('recommendations_update', {
        'recommendations': recommendations,
        'timestamp': datetime.utcnow().isoformat()
    }, room='recommendations')

def emit_alert(alert_type, message, severity='info'):
    """Emit general alerts to connected clients"""
    socketio.emit('alert', {
        'type': alert_type,
        'message': message,
        'severity': severity,
        'timestamp': datetime.utcnow().isoformat()
    }, room='alerts')