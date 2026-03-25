from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
from sqlalchemy import JSON
import os

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="viewer", nullable=False)
    reset_token = db.Column(db.String(100), unique=True, nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Parameter(db.Model):
    id = db.Column(db.String(50), primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    physical_min = db.Column(db.Float, nullable=False, default=0.0)
    physical_max = db.Column(db.Float, nullable=False, default=99999.0)
    standards = db.relationship('Standard', backref='parameter', cascade="all, delete-orphan", lazy=True)


class Standard(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    parameter_id = db.Column(db.String(50), db.ForeignKey('parameter.id'), nullable=False)
    authority = db.Column(db.String(100), nullable=False)
    standard_date = db.Column(db.String(50), nullable=False)
    max_limit = db.Column(db.Float, nullable=True)
    min_limit = db.Column(db.Float, nullable=True)
    consequence = db.Column(db.Text, nullable=True)
    solution = db.Column(db.Text, nullable=True)


class Record(db.Model):
    id = db.Column(db.String(50), primary_key=True)
    username = db.Column(db.String(80), db.ForeignKey('user.username'), nullable=False)
    timestamp = db.Column(db.String(50), nullable=False)
    source = db.Column(db.String(100), nullable=True)
    project = db.Column(db.String(100), nullable=True)
    overall_status = db.Column(db.String(20), nullable=False)
    parameters = db.Column(JSON, nullable=False) # Stores the list of parameter tests
