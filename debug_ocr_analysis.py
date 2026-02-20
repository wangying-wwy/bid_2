import fitz
import os
import easyocr
import re

reader = easyocr.Reader(['ch_sim', 'en'], gpu=False)

def debug_ocr(pdf_path):
    print(f"Analyzing {pdf_path}...")
    doc = fitz.open(pdf_path)
    page_texts = []
    
    for page_num in range(min(10, len(doc))): # Check first 10 pages
        page = doc[page_num]
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
        img_path = f"debug_page_{page_num}.png"
        pix.save(img_path)
        
        try:
            result = reader.readtext(img_path)
            page_text = ""
            for (bbox, text, conf) in result:
                if conf > 0.1: # Lower confidence for debugging
                    page_text += text + "\n"
            page_texts.append((page_num, page_text))
            print(f"--- Page {page_num} text ---")
            print(page_text)
        except Exception as e:
            print(f"OCR error on page {page_num}: {e}")
        finally:
            if os.path.exists(img_path):
                os.remove(img_path)

    doc.close()
    
    full_text = "\n".join([t[1] for t in page_texts])
    
    # Save full text for inspection
    with open("debug_full_text.txt", "w", encoding="utf-8") as f:
        f.write(full_text)
    
    print("\n\nSearching for service period patterns...")
    # Current logic
    match = re.search(r'服务周期[：:]\s*([^\n\r]+)', full_text)
    print(f"Current logic match: {match.group(1) if match else 'None'}")
    
    # Check for dates
    date_patterns = [
        r'(\d{4}年\d{1,2}月\d{1,2}日)',
        r'(\d{4}-\d{1,2}-\d{1,2})',
        r'(\d{4}\.\d{1,2}\.\d{1,2})'
    ]
    
    dates = []
    for pattern in date_patterns:
        found = re.findall(pattern, full_text)
        if found:
            dates.extend(found)
    
    print(f"Found dates: {dates}")
    
    # Check for duration
    duration_patterns = [
        r'(\d+)\s*天',
        r'(\d+)\s*日历天',
        r'(\d+)\s*个月'
    ]
    
    durations = []
    for pattern in duration_patterns:
        found = re.findall(pattern, full_text)
        if found:
            durations.extend(found)
    print(f"Found durations: {durations}")

if __name__ == "__main__":
    pdf_path = r"e:\agent_test\bid_2\contracts\20210033_深圳湾超级总部基地详细规划.pdf"
    debug_ocr(pdf_path)
