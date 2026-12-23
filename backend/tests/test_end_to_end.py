"""Customer experience checks using an isolated in-memory database."""
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


class CustomerExperienceTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        session_factory = sessionmaker(bind=self.engine)

        def test_db():
            db = session_factory()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = test_db
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.pop(get_db, None)
        self.engine.dispose()

    def test_customer_registration_and_search(self):
        response = self.client.post("/auth/register", json={
            "name": "Ravi Buyer", "email": "ravi@example.com", "password": "Password123",
        })
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["user"]["role"], "customer")
        headers = {"Authorization": "Bearer " + response.json()["access_token"]}
        self.assertEqual(self.client.get("/auth/me", headers=headers).status_code, 200)
        with patch("app.api.customer.search_live_products", return_value={"results": [{"title": "Samsung Galaxy S25"}]}):
            result = self.client.get("/customer/live-products/search", params={"q": "Galaxy"})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["results"][0]["title"], "Samsung Galaxy S25")

    def test_only_customer_routes_are_mounted(self):
        paths = set(app.openapi()["paths"])
        self.assertFalse(any(path.startswith(("/admin", "/companies")) for path in paths))
        self.assertIn("/customer/live-products/search", paths)
        self.assertNotIn("/customer/products/search", paths)
        self.assertNotIn("/customer/products/compare", paths)
        self.assertNotIn("/products", paths)

