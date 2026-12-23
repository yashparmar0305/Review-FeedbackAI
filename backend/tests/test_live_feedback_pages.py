from unittest import TestCase
from unittest.mock import patch

from app.services.live_product_service import _retailer_links, next_review_page
from app.services.live_feedback_service import analyze_live_reviews


class LiveFeedbackPageTests(TestCase):
    @patch("app.services.live_product_service._request_provider")
    def test_next_page_preserves_cursor_and_reviews(self, provider):
        provider.return_value = {"product_results": {
            "user_reviews": [{"text": "Excellent camera", "rating": 5}],
            "reviews_next_page_token": "next",
        }}
        reviews, cursor = next_review_page("listing", "current", "in", "en")
        self.assertEqual(reviews[0]["text"], "Excellent camera")
        self.assertEqual(cursor, "next")
        self.assertEqual(provider.call_args.args[0]["next_page_token"], "current")

    @patch("app.services.live_product_service._request_provider")
    def test_retailers_match_model_and_product_links(self, provider):
        provider.return_value = {"organic_results": [
            {"title": "Samsung Galaxy S25 Ultra", "link": "https://www.amazon.in/dp/ULTRA"},
            {"title": "Samsung Galaxy S25", "link": "https://www.amazon.in/dp/BASE"},
            {"title": "Samsung Galaxy S25", "link": "https://www.flipkart.com/phones"},
        ]}
        links = _retailer_links("Samsung Galaxy S25", [], "in", "en")
        self.assertEqual([link["link"] for link in links], ["https://www.amazon.in/dp/BASE"])

    @patch("app.services.live_feedback_service.generate_grounded_insights")
    def test_review_groups_and_summary_evidence(self, summarize):
        summarize.return_value = {"provider_used": "test", "overall_summary": "Summary"}
        result = analyze_live_reviews("Phone", [
            {"text": "It arrived yesterday", "rating": 5},
            {"text": "It arrived yesterday", "rating": 1},
            {"text": "It arrived yesterday", "rating": 3},
        ])
        self.assertEqual(result["counts"], {"positive": 1, "negative": 1, "neutral": 1})
        self.assertEqual(len(summarize.call_args.args[1]["review_samples"]), 3)
