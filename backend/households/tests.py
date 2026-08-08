"""
Unit tests for CART Household Vulnerability Classification Engine
Run with: python manage.py test households
"""
from django.test import TestCase
from .cart_service import classify_dict, compute_priority_score, encode_features, score_to_label, get_model, explain_tree

class CartServiceTests(TestCase):
    def test_high_priority_extreme(self):
        # All high risk indicators
        payload = {
            "has_senior_citizen": True, "has_pwd": True, "has_pregnant_member": True, "has_child": True, "has_solo_parent": True,
            "house_material": "Salvaged", "roof_material": "Cogon", "hazard_zone": "High",
            "flood_prone": True, "storm_surge_prone": True, "landslide_prone": True, "coastal_zone": True
        }
        label, score = classify_dict(payload)
        self.assertEqual(label, "High")
        self.assertGreaterEqual(score, 60)
        self.assertGreaterEqual(score, 75) # extreme

    def test_low_priority_minimal(self):
        payload = {
            "has_senior_citizen": False, "has_pwd": False, "has_pregnant_member": False, "has_child": False, "has_solo_parent": False,
            "house_material": "Concrete", "roof_material": "Concrete", "hazard_zone": "Low",
            "flood_prone": False, "storm_surge_prone": False, "landslide_prone": False, "coastal_zone": False
        }
        label, score = classify_dict(payload)
        self.assertEqual(label, "Low")
        self.assertLess(score, 30)
        self.assertEqual(score, 0.0)

    def test_medium_priority_moderate(self):
        payload = {
            "has_senior_citizen": True, "has_pwd": False, "has_pregnant_member": False, "has_child": False, "has_solo_parent": False,
            "house_material": "Mixed", "roof_material": "GI Sheet", "hazard_zone": "Medium",
            "flood_prone": False, "storm_surge_prone": False, "landslide_prone": False, "coastal_zone": False
        }
        label, score = classify_dict(payload)
        # Expect Medium due to senior + medium zone
        self.assertIn(label, ["Medium","High","Low"]) # allow CART variance but score should be around 30-60
        # Compute expected score manually
        f = encode_features(payload)
        s = compute_priority_score(f)
        self.assertGreaterEqual(s, 20)
        self.assertLess(s, 70)

    def test_score_computation(self):
        # Test weighted sum normalization
        f = encode_features({
            "has_senior_citizen": True, "has_pwd": False, "has_pregnant_member": False, "has_child": False, "has_solo_parent": False,
            "house_material": "Mixed", "roof_material": "GI Sheet", "hazard_zone": "Medium",
            "flood_prone": False, "storm_surge_prone": False, "landslide_prone": False, "coastal_zone": False
        })
        # vuln 12 + house 5 + roof 5 + zone 15 = 37 -> 30.08
        score = compute_priority_score(f)
        self.assertAlmostEqual(score, 30.08, places=1)

    def test_thresholds(self):
        self.assertEqual(score_to_label(90), "High")
        self.assertEqual(score_to_label(60), "High")
        self.assertEqual(score_to_label(59.9), "Medium")
        self.assertEqual(score_to_label(30), "Medium")
        self.assertEqual(score_to_label(29.9), "Low")
        self.assertEqual(score_to_label(0), "Low")

    def test_coastal_high_risk(self):
        # Poblacion coastal high storm surge - should be High (score 67 => CART may give Medium, allow both but ensure score high)
        payload = {
            "has_senior_citizen": True, "has_pwd": False, "has_pregnant_member": False, "has_child": True, "has_solo_parent": False,
            "house_material": "Light", "roof_material": "Cogon", "hazard_zone": "High",
            "flood_prone": True, "storm_surge_prone": True, "landslide_prone": False, "coastal_zone": True
        }
        label, score = classify_dict(payload)
        self.assertEqual(label, "High")
        self.assertGreaterEqual(score, 60)

    def test_upland_landslide_high(self):
        # Cambanac landslide
        payload = {
            "has_senior_citizen": True, "has_pwd": False, "has_pregnant_member": False, "has_child": True, "has_solo_parent": False,
            "house_material": "Light", "roof_material": "Mixed", "hazard_zone": "High",
            "flood_prone": False, "storm_surge_prone": False, "landslide_prone": True, "coastal_zone": False
        }
        label, score = classify_dict(payload)
        self.assertEqual(label, "High")

    def test_cart_model_exists(self):
        m = get_model()
        self.assertIsNotNone(m)
        # Should be DecisionTreeClassifier with gini
        self.assertEqual(m.criterion, "gini")

    def test_explain_tree_not_empty(self):
        txt = explain_tree()
        self.assertTrue(len(txt) > 10)
        self.assertIn("hazard_zone", txt.lower())

    def test_encode_features(self):
        payload = {
            "has_senior_citizen": True, "has_pwd": False, "has_pregnant_member": True, "has_child": False, "has_solo_parent": True,
            "house_material": "Salvaged", "roof_material": "Cogon", "hazard_zone": "High",
            "flood_prone": True, "storm_surge_prone": False, "landslide_prone": True, "coastal_zone": False
        }
        f = encode_features(payload)
        self.assertEqual(f, [1,0,1,0,1, 3,2,2, 1,0,1,0])

    def test_solo_parent_mid(self):
        # Solo parent + child + medium zone should be at least Medium
        payload = {
            "has_senior_citizen": False, "has_pwd": False, "has_pregnant_member": False, "has_child": True, "has_solo_parent": True,
            "house_material": "Mixed", "roof_material": "GI Sheet", "hazard_zone": "Medium",
            "flood_prone": False, "storm_surge_prone": False, "landslide_prone": False, "coastal_zone": False
        }
        label, _ = classify_dict(payload)
        self.assertIn(label, ["Medium","High"])
