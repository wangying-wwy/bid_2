from app import app, db, Contract
import sys

try:
    with app.app_context():
        # Match by path part since we know the filename
        c = Contract.query.filter(Contract.file_path.like('%20240009%')).first()
        if c:
            print(f"Contract ID: {c.id}")
            print(f"Client: {c.client_name}")
            print(f"Scale: {c.scale}")
            print(f"Period: {c.period}")
            print(f"Price: {c.price}")
        else:
            print("Contract not found matching 20240009")
except Exception as e:
    print(e)
