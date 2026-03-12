#!/bin/bash
python -c "
from dotenv import load_dotenv
load_dotenv('.env.dev')
from app import create_app
from app.db import db
app = create_app()
with app.app_context():
    db.drop_all()
    db.create_all()
print('DB reset done')
"