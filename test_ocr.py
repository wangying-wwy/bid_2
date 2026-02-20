"""Test OCR extraction on a single PDF file"""
from ocr_utils import extract_contract_info
import os

# Test on the first PDF file
test_file = "contracts/20240009_前海深港合作区总体城市设计优化.pdf"

if os.path.exists(test_file):
    print(f"Testing OCR extraction on: {test_file}")
    print("="*60)
    
    info = extract_contract_info(test_file)
    
    print("\n=== Extraction Result ===")
    print(f"Client Name (委托方/甲方): {info['client_name']}")
    print(f"Scale (项目规模): {info['scale']}")
    print(f"Period (服务周期): {info['period']}")
    print(f"Price (合同总价): {info['price']}")
    print("="*60)
else:
    print(f"File not found: {test_file}")
