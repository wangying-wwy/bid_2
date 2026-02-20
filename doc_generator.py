from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
import os
from database import Project, Contract

def generate_bid_document(project_ids, output_path, app_config, temp_dir=None):
    doc = Document()
    
    # Title
    heading = doc.add_heading('投标人近三年承担的类似业绩一览表', level=1)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Table
    table = doc.add_table(rows=1, cols=6)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    hdr_cells = table.rows[0].cells
    headers = ['项目单位', '项目名称', '项目规模', '服务周期', '合同价格（万元）', '服务质量']
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        
    # Data Data
    projects = Project.query.filter(Project.id.in_(project_ids)).all()
    
    for p in projects:
        row_cells = table.add_row().cells
        contract = p.contract
        
        row_cells[0].text = contract.client_name if contract and contract.client_name else ''
        row_cells[1].text = p.project_name
        row_cells[2].text = contract.scale if contract and contract.scale else ''
        row_cells[3].text = contract.period if contract and contract.period else ''
        row_cells[4].text = str(contract.price) if contract and contract.price else ''
        row_cells[5].text = contract.quality if contract and contract.quality else '优秀'

    # Associate Images
    from ocr_utils import extract_contract_images
    
    # Use provided temp folder or default to one in uploads
    if not temp_dir:
        temp_dir = os.path.join(app_config['UPLOAD_FOLDER'], 'temp_images')
    os.makedirs(temp_dir, exist_ok=True)

    img_counter = 1
    has_added_header = False
    
    for p in projects:
        if p.contract and p.contract.file_path:
            images = extract_contract_images(p.contract.file_path, temp_dir)
            
            for img_info in images:
                if not has_added_header:
                    doc.add_page_break()
                    doc.add_heading('附件：合同佐证材料', level=2)
                    has_added_header = True
                
                filename = img_info['filename']
                label = img_info['label']
                img_path = os.path.join(temp_dir, filename)
                
                # Add Descriptive Title
                p_text = doc.add_paragraph()
                p_text.paragraph_format.keep_with_next = True
                p_text.paragraph_format.space_before = Pt(12)
                
                run = p_text.add_run(f"附图 {img_counter}：{p.project_name} - {label}")
                run.bold = True
                run.font.size = Pt(12)
                p_text.alignment = WD_ALIGN_PARAGRAPH.CENTER
                
                try:
                    doc.add_picture(img_path, width=Cm(15))
                    last_paragraph = doc.paragraphs[-1] 
                    last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    last_paragraph.paragraph_format.space_after = Pt(12)
                except Exception as e:
                    doc.add_paragraph(f"[图片加载失败: {filename}]")
                
                img_counter += 1

    doc.save(output_path)
    return output_path
