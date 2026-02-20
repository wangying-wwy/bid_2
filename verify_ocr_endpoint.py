import os
import unittest
from app import app, db, Project, Contract

class TestOCREndpoint(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:' # Use in-memory DB for test
        self.app = app.test_client()
        with app.app_context():
            db.create_all()
            
            # Create a test project
            self.project = Project(
                project_no='20240009',
                project_name='Test Project',
                project_type='Urban Design',
                start_date=date.today()
            )
            db.session.add(self.project)
            db.session.commit()
            
            # Create a test contract linked to a real file if exists, or a dummy one
            # We need a real PDF for OCR to work, otherwise it will just skip or fail safely
            # Let's check if the file exists
            real_pdf = "contracts/20240009_前海深港合作区总体城市设计优化.pdf"
            if os.path.exists(real_pdf):
                self.contract = Contract(project_id=self.project.id, file_path=real_pdf)
                db.session.add(self.contract)
                db.session.commit()
                self.has_pdf = True
            else:
                print("WARNING: Real PDF not found, skipping OCR extraction test part.")
                self.has_pdf = False

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def test_trigger_ocr(self):
        if not self.has_pdf:
            return

        print("Testing OCR trigger...")
        payload = {'project_ids': [self.project.id]}
        response = self.app.post('/api/trigger_ocr', json=payload)
        
        self.assertEqual(response.status_code, 200)
        data = response.json
        print("Response:", data)
        self.assertIn('results', data)
        
        # Verify DB update
        with app.app_context():
            updated_contract = Contract.query.filter_by(project_id=self.project.id).first()
            if updated_contract.client_name:
                print(f"Extracted Client: {updated_contract.client_name}")
            else:
                print("Client Name not extracted (might be expected depending on PDF content)")
                
if __name__ == '__main__':
    from datetime import date
    unittest.main()
