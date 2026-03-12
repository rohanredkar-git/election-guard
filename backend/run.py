from dotenv import load_dotenv
import logging

# this must be loaded before app is imported
load_dotenv(".env.dev")
from app import create_app

logging.basicConfig(level=logging.INFO)
app = create_app()
if __name__ == "__main__":
    app.run(debug=True)
