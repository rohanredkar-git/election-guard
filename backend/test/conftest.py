# Pytest configuration and shared fixtures for backend tests.
import pytest
import sys
import os

# Add parent directory to path to import app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.db import db
from app.models import NewsOutlet, Article, ModelOutput, User
from datetime import datetime
from config import TestConfig
from sqlalchemy.pool import StaticPool

@pytest.fixture
def app():
    app = create_app(TestConfig)
    
    # Use StaticPool to keep the in-memory database alive across connections
    app.config.update({
        "SQLALCHEMY_ENGINE_OPTIONS": {
            "poolclass": StaticPool,
        }
    })

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose() # Clean up engine connections

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def sample_data(app):
    """Seed some data for testing"""
    with app.app_context():
        outlet = NewsOutlet(id="test-outlet", name="Test News", country="TestCountry")
        db.session.add(outlet)
        
        article = Article(
            id=1,
            title="Test Article",
            content="This is a test article content.",
            url="http://test.com",
            date=datetime.utcnow(),
            status="processed",
            news_outlet="test-outlet"
        )
        db.session.add(article)
        
        output = ModelOutput(
            article=1,
            model_slug="v1",
            outputs={"score": 85.5, "details": "Good article"}
        )
        db.session.add(output)
        
        db.session.commit()
        return {"article_id": 1, "outlet_id": "test-outlet"}
