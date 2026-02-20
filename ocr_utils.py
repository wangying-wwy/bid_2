import fitz  # PyMuPDF
import os
import easyocr
import re
from datetime import datetime

# Initialize EasyOCR reader for Chinese and English
# This will download models on first run
reader = easyocr.Reader(['ch_sim', 'en'], gpu=False)

def refine_period(text):
    """
    Refines the extracted period text into a day count.
    Handles explicit day counts, month counts, and date ranges.
    """
    if not text:
        return None
    
    # 1. Try to find explicit day count (e.g., "1062天", "共1062天")
    day_match = re.search(r'(\d+)\s*日?历?天', text)
    if day_match:
        return f"{day_match.group(1)}天"
    
    # 2. Try to find month count (e.g., "36个月")
    month_match = re.search(r'(\d+)\s*个?月', text)
    if month_match:
        months = int(month_match.group(1))
        return f"{months * 30}天" # Simplified conversion

    # 3. Try to find date range (e.g., "2021年12月20日至2024年11月16日")
    # Support both Chinese characters and hyphens/dots
    date_pattern = r'(\d{4})[年.-](\d{1,2})[月.-](\d{1,2})[日]?'
    dates = re.findall(date_pattern, text)
    
    if len(dates) >= 2:
        try:
            d1 = datetime(int(dates[0][0]), int(dates[0][1]), int(dates[0][2]))
            d2 = datetime(int(dates[1][0]), int(dates[1][1]), int(dates[1][2]))
            delta = abs((d2 - d1).days)
            return f"{delta}天"
        except ValueError:
            pass

    return text.strip()

def extract_contract_info(pdf_path):
    """
    Extracts contract information from PDF using EasyOCR and regex/keyword matching.
    Returns a dict with: client_name, scale, period, price.
    """
    info = {
        'client_name': None,
        'scale': None,
        'period': None,
        'price': None
    }
    
    try:
        doc = fitz.open(pdf_path)
        page_texts = [] # List of (page_num, text)
        
        # Read first 5 pages for efficiency, usually info is there
        for page_num in range(min(5, len(doc))):
            page = doc[page_num]
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            img_path = f"temp_page_{page_num}.png"
            pix.save(img_path)
            
            try:
                result = reader.readtext(img_path)
                page_text = ""
                for (bbox, text, conf) in result:
                    if conf > 0.3:
                        page_text += text + "\n"
                page_texts.append((page_num, page_text))
            except Exception as e:
                print(f"OCR error on page {page_num}: {e}")
            finally:
                if os.path.exists(img_path):
                    os.remove(img_path)

        doc.close()
        
        full_text = "\n".join([t[1] for t in page_texts])
        
        # Extract information using improved logic
        # Pattern 1: Client name (委托方, 甲方, 建设单位, or 发包人)
        if not info['client_name']:
            keywords = ['委托方', '甲方', '建设单位', '发包人']
            contractor_kws = ['乙方', '设计方', '施工方', '承包人']
            org_suffixes = ['公司', '局', '中心', '委员会', '政府', '学院', '大学', '医院', '办']
            
            candidates = [] # List of (score, text)
            
            # Simple heuristic: filter out common titles or headers that might be confused with client name
            bad_keywords = ['项目', '名称', '工程', '方案', '要求', '盖章', '签字', '日期', '电话', '委托代理人', '账户', '开户', '附图', '附件', '地址', '住所', '合同', '协议', '书']

            for p_num, p_text in page_texts:
                lines = p_text.split('\n')
                for i, line in enumerate(lines):
                    found_kw = None
                    for kw in keywords:
                        # Ensure keyword prefix matches (avoid matching mid-word if any)
                        if kw in line:
                            found_kw = kw
                            break
                    
                    if found_kw:
                        current_candidates = []
                        # 1. Check same line: after colon or just after the keyword
                        if '：' in line or ':' in line:
                            parts = re.split(r'[：:]', line, 1)
                            if len(parts) > 1:
                                val = parts[1].strip()
                                if val: current_candidates.append(val)
                        else:
                            # Try to get text after the keyword in the same line
                            val = line.split(found_kw, 1)[1].strip()
                            # Clean common leading symbols
                            val = re.sub(r'^[（(]*[：:]*', '', val).strip()
                            if val: current_candidates.append(val)
                        
                        # 2. Check the very next line if the current one only had the keyword
                        # Or if current candidates are short/suspicious
                        for offset in range(1, 4):
                            if i + offset < len(lines):
                                next_line = lines[i+offset].strip()
                                if next_line:
                                    # If next line looks like it belongs to another field, stop
                                    if any(k in next_line for k in keywords + contractor_kws) and any(s in next_line for s in ['：', ':']):
                                        break
                                    current_candidates.append(next_line)
                        
                        for c in current_candidates:
                            # 1. Basic Cleaning
                            clean_c = re.sub(r'\(.*?\)|（.*?）', '', c).strip()
                            clean_c = re.sub(r'^[：:\s(（]+', '', clean_c).strip()
                            clean_c = re.sub(r'[_\s)）]+$', '', clean_c).strip()
                            
                            # 2. Strong Filters
                            if not clean_c or len(clean_c) < 2: continue
                            if any(clean_c == kw for kw in keywords + contractor_kws): continue
                            if any(k in clean_c for k in contractor_kws): continue
                            # If it starts with numbers or common project naming patterns, skip
                            if re.match(r'^[\d\.一二三四五六七八九十、]+', clean_c): continue
                            if any(bad in clean_c for bad in bad_keywords): continue
                            
                            # 3. Scoring
                            score = 0
                            if p_num == 0: score += 50
                            if p_num == 1: score += 20
                            # Very high weight for organizational suffixes
                            if any(suffix in clean_c for suffix in org_suffixes):
                                score += 100
                            # Heavily penalize if it looks like a person's name (short) or a long paragraph
                            if len(clean_c) < 4: score -= 30
                            if len(clean_c) > 30: score -= 20
                            
                            candidates.append((score, clean_c))
            
            if candidates:
                # Prioritize candidates with higher scores and those that appear earlier in the document
                candidates.sort(key=lambda x: x[0], reverse=True)
                info['client_name'] = candidates[0][1]
        
        # Pattern 2: Project scale (项目规模)
        if not info['scale']:
            # Try: 项目规模: XXX
            match = re.search(r'项目规模[：:]\s*([^\n\r]+)', full_text)
            if match:
                info['scale'] = match.group(1).strip()
            else:
                # Try: XXX 项目规模
                match = re.search(r'([^\n\r]+?)\s*项目规模', full_text)
                if match:
                    info['scale'] = match.group(1).strip()
        
        # Pattern 3: Service period (服务周期)
        if not info['period']:
            # Search for various keywords
            period_keywords = ['服务周期', '工期', '周期', '履约期限']
            lines = full_text.split('\n')
            for i, line in enumerate(lines):
                found_kw = None
                for kw in period_keywords:
                    if kw in line:
                        found_kw = kw
                        break
                
                if found_kw:
                    # Check same line
                    candidate = ""
                    if '：' in line or ':' in line:
                        parts = re.split(r'[：:]', line, 1)
                        if len(parts) > 1:
                            candidate = parts[1].strip()
                    else:
                        candidate = line.split(found_kw, 1)[1].strip()
                    
                    # If same line is empty or short, check next 2 lines
                    if not candidate or len(candidate) < 2:
                        for offset in range(1, 3):
                            if i + offset < len(lines):
                                next_line = lines[i+offset].strip()
                                if next_line:
                                    candidate += " " + next_line
                    
                    if candidate:
                        refined = refine_period(candidate)
                        if refined:
                            info['period'] = refined
                            break
        
        # Pattern 4: Contract price (合同总价)
        if not info['price']:
            # Try: 合同总价: XXX万元 or 合同总价: XXX
            match = re.search(r'合同总价[：:]\s*(\d+(?:\.\d+)?)', full_text)
            if match:
                info['price'] = float(match.group(1))
            else:
                # Try other variations
                match = re.search(r'(\d+(?:\.\d+)?)\s*万元.*合同总价', full_text)
                if match:
                    info['price'] = float(match.group(1))
        
        print(f"Extracted from {os.path.basename(pdf_path)}: {info}")
        
    except Exception as e:
        print(f"Error processing PDF {pdf_path}: {e}")
        
    return info

def extract_contract_images(pdf_path, output_dir):
    """
    Extracts relevant pages (Cover, Scale, Price) as images.
    Returns a list of dicts: {'filename': '...', 'label': '...'}
    """
    results = []
    try:
        doc = fitz.open(pdf_path)
        
        # 1. Cover: Page 1 (index 0)
        page_indices = {0: "合同封面"}
        
        # 2. Search for Scale and Price keywords
        scale_keywords = ["规模", "建设内容", "工程内容"]
        price_keywords = ["价格", "总价", "金额", "费用", "总计"]
        
        # Scan pages for keywords (limit scanning to first 20 pages or doc length)
        # We use simple text search first for efficiency
        search_limit = min(30, len(doc))
        for i in range(search_limit):
            page = doc[i]
            text = page.get_text().lower()
            
            # If text extraction fails or is empty, it might be a scanned PDF
            # We already ran OCR in extract_contract_info, but here we need to know WHICH page
            # To be thorough, if page mapping is empty, we could re-OCR or just look for keywords in the full_text 
            # extracted during info extraction. 
            # But the user wants images, so we'll check keywords page by page.
            
            is_scale = any(kw in text for kw in scale_keywords)
            is_price = any(kw in text for kw in price_keywords)
            
            if is_scale:
                if i not in page_indices:
                    page_indices[i] = "合同规模页"
                elif "规模" not in page_indices[i]:
                    page_indices[i] += "/规模页"
            
            if is_price:
                if i not in page_indices:
                    page_indices[i] = "合同价格页"
                elif "价格" not in page_indices[i]:
                    page_indices[i] += "/价格页"

        # Sort indices to maintain order: Cover -> others
        sorted_indices = sorted(page_indices.keys())
        
        os.makedirs(output_dir, exist_ok=True)
        
        for i in sorted_indices:
            page = doc[i]
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2)) # High res
            
            # Unique filename to avoid collision in temp folder
            base_name = os.path.splitext(os.path.basename(pdf_path))[0]
            img_filename = f"{base_name}_p{i+1}.jpg"
            img_path = os.path.join(output_dir, img_filename)
            
            pix.save(img_path)
            results.append({
                'filename': img_filename,
                'label': page_indices[i]
            })
                
        doc.close()
    except Exception as e:
        print(f"Error extracting images from {pdf_path}: {e}")
        
    return results
