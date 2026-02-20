import os
import sys
from app import app, db, Project, Contract

def verify_ocr():
    print("Starting verification of OCR endpoint against REAL database...")
    
    # Context needed for DB access
    with app.app_context():
        # 1. Inspect Project
        p_no = '20240009'
        project = Project.query.filter_by(project_no=p_no).first()
        
        if not project:
            print(f"Project {p_no} not found. Creating it...")
            project = Project(
                project_no=p_no,
                project_name='前海深港合作区总体城市设计优化', # Approx name from filename
                project_type='规划设计',
                start_date=date.today()
            )
            db.session.add(project)
            db.session.commit()
            print(f"Created project {project.id}")
        else:
            print(f"Found existing project {project.id}: {project.project_name}")

        # 2. Inspect Contract
        contract = Contract.query.filter_by(project_id=project.id).first()
        pdf_path = os.path.join(app.config['CONTRACT_FOLDER'], '20240009_前海深港合作区总体城市设计优化.pdf')
        
        if not os.path.exists(pdf_path):
            print(f"ERROR: PDF file not found at {pdf_path}")
            return

        if not contract:
            print(f"Contract not linked. Linking {pdf_path}...")
            contract = Contract(project_id=project.id, file_path=pdf_path)
            db.session.add(contract)
            db.session.commit()
        else:
            print(f"Contract already linked: {contract.file_path}")
            # Ensure path is correct
            if contract.file_path != pdf_path:
                contract.file_path = pdf_path
                db.session.commit()
                print("Updated contract file path.")

        # 3. Trigger OCR via API client
        print("Triggering OCR via API...")
        client = app.test_client()
        response = client.post('/api/trigger_ocr', json={'project_ids': [project.id]})
        
        print(f"API Response Status: {response.status_code}")
        print(f"API Response Data: {response.json}")
        
        if response.status_code == 200:
            # 4. Verify Data in DB
            db.session.refresh(contract)
            print("-" * 30)
            print("Extracted Data in DB:")
            print(f"Client: {contract.client_name}")
            print(f"Scale:  {contract.scale}")
            print(f"Period: {contract.period}")
            print(f"Price:  {contract.price}")
            print("-" * 30)
            
            if contract.client_name or contract.price:
                print("SUCCESS: Data extracted and saved!")
            else:
                print("WARNING: OCR ran but no specific data was found/saved (maybe PDF plain text is tricky or image OCR failed).")
        else:
            print("FAILED: API returned error.")

if __name__ == '__main__':
    from datetime import date
    try:
        verify_ocr()
    except Exception as e:
        print(f"An error occurred: {e}")
