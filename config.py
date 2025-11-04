# Flask Application Configuration
import os
from datetime import timedelta

class Config:
    """Base configuration class"""
    
    # Security
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Database Configuration
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'postgresql://mihir:8DKc6mtQC&ZYe$@34.130.222.157:5432/employee_db'
    YOUTUBE_API_KEY = os.environ.get('YOUTUBE_API_KEY')
    PROXY_LINK = os.environ.get('PROXY_LINK')

    
    # JWT Configuration
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-string'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    
    # Redis Configuration for Caching
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    CACHE_TYPE = 'RedisCache'
    CACHE_REDIS_URL = REDIS_URL
    CACHE_DEFAULT_TIMEOUT = 300
    
    # SocketIO Configuration
    SOCKETIO_ASYNC_MODE = 'threading'
    
    # API Keys for External Services
    YOUTUBE_API_KEY = os.environ.get('YOUTUBE_API_KEY')
    INSTAGRAM_ACCESS_TOKEN = os.environ.get('INSTAGRAM_ACCESS_TOKEN')
    FACEBOOK_APP_ID = os.environ.get('FACEBOOK_APP_ID')
    FACEBOOK_APP_SECRET = os.environ.get('FACEBOOK_APP_SECRET')
    GOOGLE_TRENDS_API_KEY = os.environ.get('GOOGLE_TRENDS_API_KEY')
    
    # Pagination
    PRODUCTS_PER_PAGE = 20
    RECOMMENDATIONS_PER_PAGE = 10
    
    # File Upload Configuration
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    
    # Logging
    LOG_LEVEL = os.environ.get('LOG_LEVEL') or 'INFO'
    LOG_FILE = os.environ.get('LOG_FILE') or 'app.log'
    
    # Recommendation Engine Settings
    RECOMMENDATION_SCORE_THRESHOLD = 70
    SOCIAL_MEDIA_WEIGHT = 0.4
    GOOGLE_TRENDS_WEIGHT = 0.3
    ECOMMERCE_WEIGHT = 0.2
    FESTIVE_WEIGHT = 0.1
    
    # Inventory Thresholds
    LOW_STOCK_THRESHOLD = 10
    UNDERPERFORMER_THRESHOLD = 2500  # Weekly sales in INR
    
    # Scraping Configuration
    SCRAPING_DELAY = 2  # Seconds between requests
    MAX_RETRY_ATTEMPTS = 3
    REQUEST_TIMEOUT = 30
    
    # Airflow Configuration
    AIRFLOW_WEBSERVER_PORT = 8080
    AIRFLOW_HOME = os.environ.get('AIRFLOW_HOME') or '/opt/airflow'

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False
    WTF_CSRF_ENABLED = False
    
class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(seconds=1)
    
class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False
    
    # Enhanced security for production
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Use environment variables for sensitive data
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    
    if not SECRET_KEY:
        raise ValueError("No SECRET_KEY set for production")
    if not SQLALCHEMY_DATABASE_URI:
        raise ValueError("No DATABASE_URL set for production")

# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}