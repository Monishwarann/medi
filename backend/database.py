from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    sensor_readings = db.relationship('SensorReading', backref='user', lazy=True)
    questionnaires = db.relationship('Questionnaire', backref='user', lazy=True)
    screening_logs = db.relationship('ScreeningLog', backref='user', lazy=True)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class SensorReading(db.Model):
    __tablename__ = 'sensor_readings'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    mq135_ppm = db.Column(db.Float, nullable=False)
    mq3_ppm = db.Column(db.Float, nullable=False)
    mq7_ppm = db.Column(db.Float, nullable=False)
    saliva_ph = db.Column(db.Float, nullable=False)
    saliva_ec = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

class Questionnaire(db.Model):
    __tablename__ = 'questionnaires'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    bmi = db.Column(db.Float, nullable=False)
    smoking_history = db.Column(db.Integer, nullable=False)  # 0 or 1
    alcohol_consumption = db.Column(db.Integer, nullable=False)  # 0 or 1
    diabetes = db.Column(db.Integer, nullable=False)  # 0 or 1
    family_history = db.Column(db.Integer, nullable=False)  # 0 or 1
    weight_loss = db.Column(db.Integer, nullable=False)  # 0 or 1
    abdominal_pain = db.Column(db.Integer, nullable=False)  # 0 or 1
    appetite_changes = db.Column(db.Integer, nullable=False)  # 0 or 1
    jaundice = db.Column(db.Integer, nullable=False)  # 0 or 1
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

class ScreeningLog(db.Model):
    __tablename__ = 'screening_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    pcri_score = db.Column(db.Float, nullable=False)
    risk_level = db.Column(db.String(20), nullable=False)  # 'Low', 'Moderate', 'High'
    ai_confidence = db.Column(db.Float, nullable=False)  # Percentage confidence
    recommendations = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
