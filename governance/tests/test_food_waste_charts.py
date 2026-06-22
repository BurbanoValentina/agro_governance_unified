from django.test import SimpleTestCase

from governance.food_waste_charts import food_waste_audit_charts


class FoodWasteAuditChartsTests(SimpleTestCase):
    def test_notebook_visualizations_are_generated(self):
        charts = food_waste_audit_charts()
        image_keys = {
            "distributions",
            "country_coverage",
            "correlation",
            "trends",
            "regional_comparison",
            "residuals",
            "disparate_impact",
            "error_distribution",
            "calibration",
            "regional_attribution",
            "attribution_examples",
        }

        self.assertTrue(image_keys.issubset(charts))
        self.assertTrue(all(len(charts[key]) > 1000 for key in image_keys))
        self.assertGreater(charts["latam_share"], 0)
        self.assertLess(charts["latam_share"], 100)
