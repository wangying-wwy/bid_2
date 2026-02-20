"""
Re-extraction script to process all PDF contracts and update database.
This script will:
1. Find all contracts in the database
2. Re-run OCR extraction on each PDF
3. Update the contract records with extracted information
"""

import os
import sys
from database import db, Contract
from ocr_utils import extract_contract_info
from app import app

def reprocess_all_contracts():
    """Re-process all PDF contracts and update database."""
    with app.app_context():
        contracts = Contract.query.all()
        total = len(contracts)
        print(f"Found {total} contracts to process")
        
        success_count = 0
        error_count = 0
        
        for i, contract in enumerate(contracts, 1):
            print(f"\n[{i}/{total}] Processing: {contract.file_path}")
            
            if not os.path.exists(contract.file_path):
                print(f"  ERROR: File not found: {contract.file_path}")
                error_count += 1
                continue
            
            try:
                # Extract information from PDF
                info = extract_contract_info(contract.file_path)
                
                # Update contract record
                if info['client_name']:
                    contract.client_name = info['client_name']
                if info['scale']:
                    contract.scale = info['scale']
                if info['period']:
                    contract.period = info['period']
                if info['price']:
                    contract.price = info['price']
                
                db.session.add(contract)
                success_count += 1
                print(f"  ✓ Updated: {info}")
                
            except Exception as e:
                print(f"  ERROR: {e}")
                error_count += 1
        
        # Commit all changes
        try:
            db.session.commit()
            print(f"\n{'='*60}")
            print(f"Re-processing complete!")
            print(f"  Success: {success_count}/{total}")
            print(f"  Errors: {error_count}/{total}")
            print(f"{'='*60}")
        except Exception as e:
            db.session.rollback()
            print(f"\nERROR committing to database: {e}")

if __name__ == '__main__':
    print("Starting contract re-extraction process...")
    print("This may take several minutes depending on the number of PDFs.\n")
    reprocess_all_contracts()
