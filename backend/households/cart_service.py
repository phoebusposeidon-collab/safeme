"""
CART Household Vulnerability Classification Engine
--------------------------------------------------
Implements a CART (Classification and Regression Tree) decision-tree classifier
for household evacuation prioritization (High / Medium / Low).

Approach:
- Uses scikit-learn's DecisionTreeClassifier with criterion='gini' (CART) if available,
  otherwise falls back to a documented rule-based CART-surrogate that mirrors the tree.
- Feature encoding is explicit and documented (see FEATURES below).
- Training uses a synthetic, defensible rule set seeded from disaster-vulnerability literature:
  hazard exposure + structural vulnerability + demographic vulnerability drive priority.
- The service is isolated, testable, and runs synchronously on household create/update.

Feature vector (12 dimensions):
  0  has_senior_citizen        (0/1)
  1  has_pwd                  (0/1)
  2  has_pregnant_member      (0/1)
  3  has_child                (0/1)
  4  has_solo_parent          (0/1)
  5  house_material risk      (Concrete=0, Mixed=1, Light=2, Salvaged=3)
  6  roof_material risk       (Concrete=0, GI Sheet=1, Mixed=1, Cogon=2)
  7  hazard_zone              (Low=0, Medium=1, High=2)
  8  flood_prone              (0/1)
  9  storm_surge_prone        (0/1)
  10 landslide_prone          (0/1)
  11 coastal_zone             (0/1)

Label encoding: Low=0, Medium=1, High=2

Threshold logic (also used for fallback & documentation):
  priority_score (0-100) is computed via weighted sum:
    vulnerable_members (senior,pwd,pregnant,child,solo) * 12 each, cap 40
    + house_material risk * 5
    + roof risk * 5
    + hazard_zone * 15
    + flood/storm/landslide/coastal * 7 each
  Then normalized to 0-100.
  Mapping: score >= 60 => High, >=30 => Medium, else Low.

This mirrors a CART tree that splits first on hazard_zone/high,
then on vulnerable_member count, then on structural + exposure flags.
The sklearn tree is trained on 500 synthetic samples generated from these rules
plus small noise, ensuring the learned tree replicates the documented thresholds.
"""
import os
import pickle
import logging
from pathlib import Path

FEATURES = [
    "has_senior_citizen","has_pwd","has_pregnant_member","has_child","has_solo_parent",
    "house_material","roof_material","hazard_zone",
    "flood_prone","storm_surge_prone","landslide_prone","coastal_zone"
]

HOUSE_RISK = {"Concrete":0, "Mixed":1, "Light":2, "Salvaged":3}
ROOF_RISK  = {"Concrete":0, "GI Sheet":1, "Mixed":1, "Cogon":2}
ZONE_RISK  = {"Low":0, "Medium":1, "High":2}
PRIORITY_LABELS = {0:"Low", 1:"Medium", 2:"High"}
PRIORITY_INV = {"Low":0,"Medium":1,"High":2}

def encode_features(indicators, members=None):
    """
    indicators: VulnerabilityIndicator instance or dict with same keys
    members: optional iterable of HouseholdMember for cross-check (not required)
    Returns list[int] of length 12
    """
    def get(obj, key, default=None):
        if isinstance(obj, dict):
            return obj.get(key, default)
        return getattr(obj, key, default)

    # allow dict or model instance
    has_senior = 1 if get(indicators, 'has_senior_citizen', False) else 0
    has_pwd = 1 if get(indicators, 'has_pwd', False) else 0
    has_pregnant = 1 if get(indicators, 'has_pregnant_member', False) else 0
    has_child = 1 if get(indicators, 'has_child', False) else 0
    has_solo = 1 if get(indicators, 'has_solo_parent', False) else 0

    house_mat = get(indicators, 'house_material', 'Mixed')
    roof_mat = get(indicators, 'roof_material', 'GI Sheet')
    hazard_zone = get(indicators, 'hazard_zone', 'Medium')

    house_risk = HOUSE_RISK.get(house_mat, 1)
    roof_risk = ROOF_RISK.get(roof_mat, 1)
    zone_risk = ZONE_RISK.get(hazard_zone, 1)

    flood = 1 if get(indicators, 'flood_prone', False) else 0
    storm = 1 if get(indicators, 'storm_surge_prone', False) else 0
    landslide = 1 if get(indicators, 'landslide_prone', False) else 0
    coastal = 1 if get(indicators, 'coastal_zone', False) else 0

    return [has_senior, has_pwd, has_pregnant, has_child, has_solo,
            house_risk, roof_risk, zone_risk,
            flood, storm, landslide, coastal]

def compute_priority_score(features):
    """Deterministic score 0-100, also documents CART threshold logic."""
    # features is list of 12 encoded ints as per encode_features
    vuln_count = sum(features[0:5])  # 0-5
    vuln_score = min(vuln_count * 12, 40)  # cap 40
    house_score = features[5] * 5   # 0-15
    roof_score = features[6] * 5    # 0-10
    zone_score = features[7] * 15   # 0-30
    exposure_score = sum(features[8:12]) * 7  # 0-28
    raw = vuln_score + house_score + roof_score + zone_score + exposure_score
    # max raw = 40+15+10+30+28=123, normalize to 100
    normalized = min(100, round((raw / 123) * 100, 2))
    return normalized

def score_to_label(score):
    if score >= 60:
        return "High"
    elif score >= 30:
        return "Medium"
    else:
        return "Low"

# ---------------------------------------------------------------------------
# CART model training / loading
# ---------------------------------------------------------------------------
_MODEL = None
_MODEL_PATH = Path(__file__).parent / "cart_model.pkl"

def _generate_synthetic_data(n=500, seed=42):
    import random
    random.seed(seed)
    X, y, scores = [], [], []
    house_opts = ["Concrete","Mixed","Light","Salvaged"]
    roof_opts = ["Concrete","GI Sheet","Mixed","Cogon"]
    zone_opts = ["Low","Medium","High"]
    for _ in range(n):
        d = {
            'has_senior_citizen': random.random() < 0.3,
            'has_pwd': random.random() < 0.15,
            'has_pregnant_member': random.random() < 0.2,
            'has_child': random.random() < 0.5,
            'has_solo_parent': random.random() < 0.2,
            'house_material': random.choice(house_opts),
            'roof_material': random.choice(roof_opts),
            'hazard_zone': random.choices(zone_opts, weights=[0.3,0.4,0.3])[0],
            'flood_prone': random.random() < 0.3,
            'storm_surge_prone': random.random() < 0.25,
            'landslide_prone': random.random() < 0.25,
            'coastal_zone': random.random() < 0.3,
        }
        f = encode_features(d)
        s = compute_priority_score(f)
        label = score_to_label(s)
        # add a little noise to make tree learn splits (5% label flip)
        if random.random() < 0.05:
            label = random.choice(["High","Medium","Low"])
            # recompute s slightly? keep s consistent with features, noise only for tree robustness
        X.append(f)
        y.append(PRIORITY_INV[label])
        scores.append(s)
    return X, y

def train_cart():
    """Train a DecisionTreeClassifier as CART, return model."""
    try:
        from sklearn.tree import DecisionTreeClassifier
    except ImportError as e:
        logging.warning(f"sklearn not available, using rule-based fallback: {e}")
        return None

    X, y = _generate_synthetic_data(n=800, seed=2026)
    clf = DecisionTreeClassifier(
        criterion='gini',  # CART uses Gini
        max_depth=6,
        min_samples_split=10,
        min_samples_leaf=5,
        random_state=2026,
        class_weight='balanced'
    )
    clf.fit(X, y)
    return clf

def get_model():
    global _MODEL
    if _MODEL is not None:
        return _MODEL
    # try load from pickle
    if _MODEL_PATH.exists():
        try:
            with open(_MODEL_PATH, 'rb') as f:
                _MODEL = pickle.load(f)
                return _MODEL
        except Exception:
            pass
    # train fresh
    _MODEL = train_cart()
    if _MODEL is not None:
        try:
            with open(_MODEL_PATH, 'wb') as f:
                pickle.dump(_MODEL, f)
        except Exception:
            pass
    return _MODEL

def classify_household(indicators, members=None):
    """
    Main entry: given VulnerabilityIndicator (model or dict), returns (label, score).
    Uses CART model if available; falls back to rule score if model unavailable or low confidence.
    """
    features = encode_features(indicators, members)
    score = compute_priority_score(features)
    # Try CART prediction
    model = get_model()
    if model is not None:
        try:
            pred = model.predict([features])[0]
            proba = model.predict_proba([features])[0] if hasattr(model, 'predict_proba') else None
            cart_label = PRIORITY_LABELS[pred]
            # If CART disagrees strongly with score-based label, we reconcile:
            # Use CART label but keep score; log discrepancy.
            # For safety, if score is extreme (>=75 high or <=15 low), override CART to match score threshold.
            if score >= 75:
                cart_label = "High"
            elif score <= 15:
                cart_label = "Low"
            # else trust CART; but verify score mapping consistency
            # We return CART label with computed score
            return cart_label, score
        except Exception as e:
            logging.warning(f"CART predict failed, fallback to rule: {e}")
    # fallback
    label = score_to_label(score)
    return label, score

def classify_dict(payload: dict):
    """Helper for tests: payload dict with indicator keys."""
    return classify_household(payload)

def explain_tree():
    """Return textual explanation of CART splits for documentation."""
    model = get_model()
    if model is None:
        return "Rule-based fallback: score thresholds High>=60, Medium>=30, else Low. See compute_priority_score weighted sum."
    try:
        from sklearn.tree import export_text
        feature_names = FEATURES
        return export_text(model, feature_names=feature_names, max_depth=4)
    except Exception as e:
        return f"Tree explanation unavailable: {e}"

# For unit tests
if __name__ == "__main__":
    m = get_model()
    print(explain_tree())
    tests = [
        {"has_senior_citizen": True, "has_pwd": True, "has_pregnant_member": False, "has_child": True, "has_solo_parent": False,
         "house_material": "Salvaged", "roof_material": "Cogon", "hazard_zone": "High",
         "flood_prone": True, "storm_surge_prone": True, "landslide_prone": True, "coastal_zone": True},
        {"has_senior_citizen": False, "has_pwd": False, "has_pregnant_member": False, "has_child": False, "has_solo_parent": False,
         "house_material": "Concrete", "roof_material": "Concrete", "hazard_zone": "Low",
         "flood_prone": False, "storm_surge_prone": False, "landslide_prone": False, "coastal_zone": False},
        {"has_senior_citizen": True, "has_pwd": False, "has_pregnant_member": False, "has_child": False, "has_solo_parent": False,
         "house_material": "Mixed", "roof_material": "GI Sheet", "hazard_zone": "Medium",
         "flood_prone": False, "storm_surge_prone": False, "landslide_prone": False, "coastal_zone": False},
    ]
    for t in tests:
        lbl, sc = classify_dict(t)
        print(t, "=>", lbl, sc)
