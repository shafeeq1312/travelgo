import os
from datetime import timedelta

class Config:
    """Application configuration class."""
    
    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY', 'travelgo-secret-key-change-in-production')
    
    # DynamoDB credentials are resolved by AWS IAM role on EC2.
    # Region is set via AWS_REGION env variable or defaults to ap-south-1.
    AWS_REGION = os.environ.get('AWS_REGION', 'ap-south-1')
    
    # Session settings
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    # Mail settings (for notifications)
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    MAIL_USE_TLS = True
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@travelgo.com')
    
    # Invoice settings
    INVOICE_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'invoices')
    
    # Debug mode
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
