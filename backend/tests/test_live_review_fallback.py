from unittest import TestCase
from unittest.mock import patch

from app.services.live_product_service import _phone_model, _same_model_reviews


class LiveReviewFallbackTests(TestCase):
    def test_distinguishes_model_variants(self):
        self.assertEqual(_phone_model("Samsung Galaxy S25 5G 256GB"), _phone_model("Samsung S25 128GB"))
        self.assertNotEqual(_phone_model("Samsung Galaxy S25"), _phone_model("Samsung Galaxy S25 Ultra"))
        self.assertNotEqual(_phone_model("Samsung Galaxy S25"), _phone_model("Samsung Galaxy S25+"))
        self.assertNotEqual(_phone_model("iPhone 16 Pro"), _phone_model("iPhone 16 Pro Max"))
        self.assertNotEqual(_phone_model("Pixel 9"), _phone_model("Pixel 9a"))

    @patch("app.services.live_product_service._request_provider")
    @patch("app.services.live_product_service.search_live_products")
    def test_fallback_rejects_other_models(self, search, provider):
        search.return_value = {"results": [
            {"title": "Samsung Galaxy S25 Ultra", "page_token": "ultra", "review_count": 100},
            {"title": "Samsung Galaxy S25", "page_token": "base", "review_count": 20},
        ]}
        provider.return_value = {"product_results": {
            "title": "Samsung Galaxy S25", "user_reviews": [{"text": "Good camera", "rating": 5}],
        }}
        reviews, listing, token, cursor = _same_model_reviews("Samsung Galaxy S25 256GB", "in", "en")
        self.assertEqual(reviews[0]["text"], "Good camera")
        self.assertEqual(listing, "Samsung Galaxy S25")
        self.assertEqual(token, "base")
        self.assertIsNone(cursor)
        self.assertEqual(provider.call_count, 1)
        self.assertEqual(provider.call_args.args[0]["page_token"], "base")
