from flask import Flask
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")

@app.route("/")
def index():
    return {"message": "Hello, World!"}

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", False))