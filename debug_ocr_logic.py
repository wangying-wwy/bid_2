import os
import sys
from app import app
from database import db, Contract
from ocr_utils import reader, extract_contract_info
import re

def debug_ocr():
    with app.app_context():
        contract = Contract.query.first()
        if not contract:
            print("No contracts found in database.")
            return
        
        pdf_path = contract.file_path
        print(f"Debug OCR for: {pdf_path}")
        
        import fitz
        doc = fitz.open(pdf_path)
        full_text = ""
        for page_num in range(min(5, len(doc))):
            page = doc[page_num]
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            img_path = f"debug_page_{page_num}.png"
            pix.save(img_path)
            result = reader.readtext(img_path)
            for (bbox, text, conf) in result:
                full_text += text + "\n"
            os.remove(img_path)
        
        print("\n--- RAW OCR TEXT SAVED TO debug_text.txt ---")
        with open("debug_text.txt", "w", encoding="utf-8") as f:
            f.write(full_text)
        print("--- END ---\n")
        
        # Test the improved logic
        info = extract_contract_info(pdf_path)
        print("\n--- FINAL EXTRACTED INFO ---")
        print(info)
        print("--- END ---")

if __name__ == '__main__':
    debug_ocr()
