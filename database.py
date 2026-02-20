from flask_sqlalchemy import SQLAlchemy
from datetime import date

db = SQLAlchemy()

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_no = db.Column(db.String(100), unique=True, nullable=False)
    project_name = db.Column(db.String(255), nullable=False)
    project_type = db.Column(db.String(100), nullable=False)
    project_level = db.Column(db.String(50))
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    manager = db.Column(db.String(100))
    # Relationship to contract
    contract = db.relationship('Contract', backref='project', uselist=False, cascade="all, delete-orphan")

class Contract(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)  # Path to the PDF file
    client_name = db.Column(db.String(255)) # Project Unit (甲方)
    scale = db.Column(db.String(255))       # Project Scale
    period = db.Column(db.String(100))      # Service Period
    price = db.Column(db.Float)             # Contract Price (in 10k CNY)
    quality = db.Column(db.String(50), default='优秀') # Service Quality

def init_db(app):
    db.init_app(app)
    with app.app_context():
        db.create_all()
