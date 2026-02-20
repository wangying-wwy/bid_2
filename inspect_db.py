from app import app
from database import db, Project, Contract

with app.app_context():
    projects = Project.query.all()
    print(f"{'ID':<4} | {'Project Name':<40} | {'Client Name':<40}")
    print("-" * 90)
    for p in projects:
        c = p.contract
        client = c.client_name if c else "NO CONTRACT"
        print(f"{p.id:<4} | {p.project_name[:40]:<40} | {client[:40]:<40}")
