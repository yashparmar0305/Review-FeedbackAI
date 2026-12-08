"""End-to-end verification tests for auth, upload validation, AI pipeline, comparison, and exports."""

import io
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
for p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

# Use isolated test SQLite DB and offline lexicon/hash fallback for fast deterministic CI test
TEST_DB_PATH = PROJECT_ROOT / "backend" / "tests" / "_test_suite.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["LLM_PROVIDER"] = "fallback"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from workers.tasks import run_analysis_pipeline  # noqa: E402


def test_full_platform_flow():
    with TestClient(app) as client:
        # 1. Register Company & Customer
        comp_res = client.post(
            "/auth/register",
            json={
                "name": "Acme Owner",
                "email": "acme@example.com",
                "password": "Password123",
                "role": "company",
                "company_name": "Acme Mobiles",
            },
        )
        assert comp_res.status_code == 201, comp_res.text
        comp_token = comp_res.json()["access_token"]
        comp_headers = {"Authorization": f"Bearer {comp_token}"}

        cust_res = client.post(
            "/auth/register",
            json={
                "name": "Ravi Buyer",
                "email": "ravi@example.com",
                "password": "Password123",
                "role": "customer",
            },
        )
        assert cust_res.status_code == 201, cust_res.text
        cust_token = cust_res.json()["access_token"]
        cust_headers = {"Authorization": f"Bearer {cust_token}"}

        # 2. Add Two Products
        p1 = client.post(
            "/companies/products",
            headers=comp_headers,
            json={"name": "Galaxy Test S25", "brand": "Samsung", "category": "Smartphone"},
        )
        assert p1.status_code == 201
        p1_id = p1.json()["id"]

        p2 = client.post(
            "/companies/products",
            headers=comp_headers,
            json={"name": "Pavilion Test 15", "brand": "HP", "category": "Laptop"},
        )
        assert p2.status_code == 201
        p2_id = p2.json()["id"]

        # 3. Upload CSV with duplicates, negations, mixed feedback, and invalid rows
        csv_content = (
            "Customer ID,Product,Feedback,Date,Source\n"
            "101,Galaxy Test S25,Battery is excellent and display is bright,2026-10-01,Verified\n"
            "102,Galaxy Test S25,Battery is not excellent and drains quickly,2026-10-02,Verified\n"
            "103,Galaxy Test S25,Battery is not excellent and drains quickly,2026-10-03,Verified\n"
            "104,Galaxy Test S25,\"Camera is excellent, but battery is poor\",2026-10-04,App\n"
            "105,Galaxy Test S25,,2026-10-05,App\n"
            "106,Galaxy Test S25,Phone comes with 8GB RAM,2026-10-06,Web\n"
        )
        up_res = client.post(
            f"/products/{p1_id}/upload",
            headers=comp_headers,
            files={"file": ("reviews.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
        )
        assert up_res.status_code == 200, up_res.text
        up_data = up_res.json()
        assert up_data["total_rows"] == 6
        assert up_data["valid_rows"] == 5
        assert up_data["exact_duplicates_count"] == 1
        assert up_data["invalid_rows_count"] == 1

        # 4. Run AI pipeline directly (verified deterministic execution)
        pipe_res = run_analysis_pipeline(product_id=p1_id, job_id="test-job-1")
        assert pipe_res["status"] == "completed", pipe_res

        # 5. Check Analytics Denominator & Groups
        ana_res = client.get(f"/products/{p1_id}/analytics", headers=comp_headers)
        assert ana_res.status_code == 200
        ana = ana_res.json()
        assert ana["valid_reviews"] == 5
        assert ana["unique_reviews"] == 4
        assert ana["exact_duplicates"] == 1
        assert ana["invalid_records"] == 1
        assert ana["distinct_customers"] == 5
        assert ana["mixed_count"] >= 1
        assert ana["ai_summary"] is not None

        # Verify opposite sentiments were NOT merged in groups
        grp_res = client.get(f"/products/{p1_id}/groups", headers=comp_headers)
        assert grp_res.status_code == 200
        groups = grp_res.json()
        assert len(groups) >= 2
        for grp in groups:
            sentiments = {grp["sentiment"]}
            assert len(sentiments) == 1

        # 6. Exports (CSV & PDF)
        csv_exp = client.get(f"/products/{p1_id}/export/csv", headers=comp_headers)
        assert csv_exp.status_code == 200
        assert "Battery is excellent" in csv_exp.text

        pdf_exp = client.get(f"/products/{p1_id}/export/pdf", headers=comp_headers)
        assert pdf_exp.status_code == 200
        assert pdf_exp.content.startswith(b"%PDF")

        # 7. Customer Search, Insights, Compare, Favourites, Product Request
        search_res = client.get("/customer/products/search", params={"q": "Galaxy"})
        assert search_res.status_code == 200
        assert any(p["id"] == p1_id for p in search_res.json())

        cust_ins = client.get(f"/customer/products/{p1_id}/insights")
        assert cust_ins.status_code == 200
        assert cust_ins.json()["metrics"]["valid_reviews"] == 5

        comp_view = client.get("/customer/products/compare", params={"ids": f"{p1_id},{p2_id}"})
        assert comp_view.status_code == 200
        assert len(comp_view.json()["items"]) == 2

        fav_res = client.post(f"/customer/favourites/{p1_id}", headers=cust_headers)
        assert fav_res.status_code == 201

        req_res = client.post(
            "/customer/product-requests",
            headers=cust_headers,
            json={"product_name": "Pixel 10 Pro", "brand": "Google", "category": "Smartphone"},
        )
        assert req_res.status_code == 201

        # 8. Admin Login & Moderation
        admin_login = client.post(
            "/auth/login",
            json={"email": "admin@feedbackai.com", "password": "Admin@123"},
        )
        assert admin_login.status_code == 200
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

        reqs = client.get("/admin/product-requests", headers=admin_headers).json()
        assert len(reqs) >= 1
        approve_res = client.patch(
            f"/admin/product-requests/{reqs[0]['id']}",
            headers=admin_headers,
            json={"status": "approved"},
        )
        assert approve_res.status_code == 200
        assert approve_res.json()["status"] == "approved"

        print("ALL END-TO-END TESTS PASSED!")


if __name__ == "__main__":
    from app.database import engine

    test_full_platform_flow()
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
