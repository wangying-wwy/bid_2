import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, send_file
from database import db, init_db, Project, Contract
from datetime import datetime, timedelta, date
import pandas as pd
from io import BytesIO
from ocr_utils import extract_contract_info, extract_contract_images
from doc_generator import generate_bid_document

load_dotenv() # Load variables from .env if present

app = Flask(__name__)

# Basic Flask Configuration
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-key-please-change-in-production')

# Database Configuration
# Default to SQLite but allow override via DATABASE_URL
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///bid_database.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Folder Configurations
app.config['UPLOAD_FOLDER'] = os.environ.get('UPLOAD_FOLDER', 'uploads')
app.config['CONTRACT_FOLDER'] = os.environ.get('CONTRACT_FOLDER', 'contracts')

# Ensure upload directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['CONTRACT_FOLDER'], exist_ok=True)

# Initialize database
init_db(app)

@app.route('/')
def index():
    return render_template('index.html')

# Placeholder for other routes - to be implemented in next steps
@app.route('/database')
def database_page():
    return render_template('database.html')

@app.route('/search')
def search_page():
    return render_template('search.html')

@app.route('/generate')
def generate_page():
    return render_template('generate.html')

# API Routes
@app.route('/api/upload_excel', methods=['POST'])
def upload_excel():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filepath)
        
        try:
            df = pd.read_excel(filepath)
            print(f"DEBUG: Columns found in Excel: {df.columns.tolist()}")
            
            # Expected columns mapping
            # 项目编号、项目名称、项目类型、项目级别、项目开始时间、项目结束时间、项目负责人
            
            count = 0
            for index, row in df.iterrows():
                # print(f"DEBUG: Processing row {index}: {row.to_dict()}")
                p_no = str(row.get('项目编号', '')).strip()
                if not p_no or p_no == 'nan': continue
                
                # Check exist
                project = Project.query.filter_by(project_no=p_no).first()
                if not project:
                    project = Project(project_no=p_no)
                
                project.project_name = str(row.get('项目名称', ''))
                project.project_type = str(row.get('项目类型', ''))
                project.project_level = str(row.get('项目级别', ''))
                project.manager = str(row.get('项目负责人', ''))
                
                # Date handling
                try:
                    project.start_date = pd.to_datetime(row.get('项目开始时间')).date()
                    if pd.notna(row.get('项目结束时间')):
                        project.end_date = pd.to_datetime(row.get('项目结束时间')).date()
                except:
                    continue # Skip invalid dates
                
                db.session.add(project)
                count += 1
            
            db.session.commit()
            return jsonify({'message': f'Successfully imported {count} projects.'})
            
        except Exception as e:
            return jsonify({'error': str(e)}), 500

@app.route('/api/upload_pdf', methods=['POST'])
def upload_pdf():
    files = request.files.getlist('files')
    results = []
    
    
    for file in files:
        if file.filename == '': continue
        
        filename = file.filename
        filepath = os.path.join(app.config['CONTRACT_FOLDER'], filename)
        file.save(filepath)
        
        # Attempt to match project by filename (ProjectNo + Name)
        # Simple heuristic: try to find project no in filename
        # Or iterate all projects and check if project_no is in filename
        
        matched_project = None
        projects = Project.query.all()
        for p in projects:
            if p.project_no in filename:
                matched_project = p
                break
        
        if matched_project:
            # Create or update contract
            contract = Contract.query.filter_by(project_id=matched_project.id).first()
            if not contract:
                contract = Contract(project_id=matched_project.id, file_path=filepath)
            else:
                contract.file_path = filepath
                
            db.session.add(contract)
            results.append(f"Linked {filename} to {matched_project.project_name}")
        else:
            results.append(f"Could not link {filename} to any project.")
            
    db.session.commit()
    return jsonify({'results': results})

@app.route('/api/projects', methods=['GET'])
def get_projects():
    project_type = request.args.get('project_type')
    
    if not project_type:
        # Return all projects (limit to 50 for performance) sorted by id desc
        projects = Project.query.order_by(Project.id.desc()).limit(50).all()
    else:
        # Logic: Start date within last 3 years, and has an end date (planned/completed)
        three_years_ago = date.today() - timedelta(days=365*3)
        
        projects = Project.query.filter(
            Project.project_type.contains(project_type),
            Project.start_date >= three_years_ago,
            Project.end_date.isnot(None)
        ).all()
    
    return jsonify([{
        'id': p.id,
        'project_no': p.project_no,
        'project_name': p.project_name,
        'project_type': p.project_type,
        'start_date': p.start_date.isoformat(),
        'end_date': p.end_date.isoformat() if p.end_date else '-',
        'has_contract': p.contract is not None
    } for p in projects])

@app.route('/api/generate_preview', methods=['POST'])
def generate_preview():
    data = request.json
    project_ids = data.get('project_ids', [])
    
    if not project_ids:
        return jsonify({'error': 'No projects selected'}), 400
        
    projects = Project.query.filter(Project.id.in_(project_ids)).all()
    
    preview_data = []
    images = [] # This would be URLs to images for frontend preview
    
    for p in projects:
        c = p.contract
        preview_data.append({
            'client_name': c.client_name if c else '',
            'project_name': p.project_name,
            'scale': c.scale if c else '',
            'period': c.period if c else '',
            'price': c.price if c else '',
            'quality': c.quality if c else '优秀'
        })
        
        # For prototype: just sending a placeholder or existing logic for images
        # In real app: generate images if not exists, and return URLs
        # Here we skip image generation for PREVIEW to save time, 
        # but we can implement a separate route for fetching images per project
        
    return jsonify({'table': preview_data})

@app.route('/api/trigger_ocr', methods=['POST'])
def trigger_ocr():
    data = request.json
    project_ids = data.get('project_ids', [])
    
    if not project_ids:
        return jsonify({'error': 'No projects selected'}), 400
        
    projects = Project.query.filter(Project.id.in_(project_ids)).all()
    results = []
    all_images = []
    
    # Ensure static temp folder for browser preview
    temp_preview_dir = os.path.join(app.static_folder, 'temp_previews')
    os.makedirs(temp_preview_dir, exist_ok=True)
    
    
    for p in projects:
        contract = Contract.query.filter_by(project_id=p.id).first()
        if not contract or not contract.file_path or not os.path.exists(contract.file_path):
            results.append(f"Project {p.project_name}: No valid contract file found.")
            continue
            
        try:
            # 1. Perform OCR extraction for data
            info = extract_contract_info(contract.file_path)
            
            updated_fields = []
            if info.get('client_name'): 
                contract.client_name = info['client_name']
                updated_fields.append('Client')
            if info.get('scale'): 
                contract.scale = info['scale']
                updated_fields.append('Scale')
            if info.get('period'): 
                contract.period = info['period']
                updated_fields.append('Period')
            if info.get('price'): 
                contract.price = info['price']
                updated_fields.append('Price')
                
            db.session.add(contract)
            
            # 2. Extract images for preview
            images = extract_contract_images(contract.file_path, temp_preview_dir)
            
            proj_image_data = {
                'project_name': p.project_name,
                'images': images # List of {filename, label}
            }
            all_images.append(proj_image_data)
            
            if updated_fields:
                results.append(f"Project {p.project_name}: Updated {', '.join(updated_fields)}")
            else:
                results.append(f"Project {p.project_name}: OCR ran but no new data found.")
                
        except Exception as e:
            results.append(f"Project {p.project_name}: Error during OCR - {str(e)}")
            
    db.session.commit()
    return jsonify({
        'results': results,
        'images': all_images
    })

@app.route('/api/download_doc', methods=['POST'])
def download_doc():
    data = request.json
    project_ids = data.get('project_ids', [])
    
    if not project_ids:
        return jsonify({'error': 'No projects selected'}), 400
        
    
    output_filename = f"bid_performance_{datetime.now().strftime('%Y%m%d%H%M%S')}.docx"
    output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
    temp_preview_dir = os.path.join(app.static_folder, 'temp_previews')
    
    try:
        generate_bid_document(project_ids, output_path, app.config, temp_dir=temp_preview_dir)
        return send_file(output_path, as_attachment=True)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/download_template')
def download_template():
    # Create a DataFrame with the expected columns
    columns = ['项目编号', '项目名称', '项目类型', '项目级别', '项目开始时间', '项目结束时间', '项目负责人']
    df = pd.DataFrame(columns=columns)
    
    # Create an example row
    example_row = {
        '项目编号': 'XM2023001',
        '项目名称': '示例项目-软件开发',
        '项目类型': '软件开发',
        '项目级别': '省级',
        '项目开始时间': '2023-01-01',
        '项目结束时间': '2023-12-31',
        '项目负责人': '张三'
    }
    df = pd.concat([df, pd.DataFrame([example_row])], ignore_index=True)
    
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False)
        
    output.seek(0)
    
    return send_file(output, as_attachment=True, download_name='项目导入模板.xlsx', mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
