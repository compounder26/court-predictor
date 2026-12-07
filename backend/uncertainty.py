"""Read-only adapter; pilot or partially prepared intervals never reach the UI."""
from collections import OrderedDict
import json


class Uncertainty:
    def __init__(self, catalog):
        self.catalog = catalog
        self.cache = OrderedDict()

    def predict(self, descriptor, x, survival, court_name, classification):
        release = self.catalog.data.get("uncertainty_release", {})
        if release.get("status") != "validated":
            return {"available": False, "reason": "scientific_validation_pending"}, None, None
        if (release.get("expected_models") != len(self.catalog.models)
                or not all(m.get("uncertainty") for m in self.catalog.models)):
            raise ValueError("A validated uncertainty release must include every served model")
        support = release.get("court_support", {}).get(str(descriptor["checkpoint"]), {}).get(court_name, {})
        if descriptor.get("family") != "km" and not support.get("available"):
            return {"available": False, "reason": support.get("reason", "uncertainty_court_support_missing")}, None, None
        artifact = descriptor["uncertainty"]
        path = artifact["path"]
        if path not in self.cache:
            receipt = json.loads(self.catalog.verify(artifact["receipt_path"], artifact["receipt_sha256"]).read_text("utf-8"))
            if (receipt.get("status") != "validated" or descriptor["sha256"] not in receipt.get("point_model_sha256", [])
                    or receipt.get("state_sha256") != artifact["sha256"]):
                raise ValueError("Uncertainty receipt does not bind the selected point model")
            import joblib
            large = descriptor.get("family") == "rsf"
            candidates = [key for key,value in self.cache.items() if (value.get("kind") == "forest") == large]
            cap = 1 if large else 6
            if len(candidates) >= cap:
                del self.cache[candidates[0]]
            state = joblib.load(self.catalog.verify(path, artifact["sha256"]))
            if not state.get("validated") or descriptor["sha256"] not in state.get("point_model_sha256", []):
                raise ValueError("Uncertainty state does not bind the selected point model")
            # Retain one large forest plus a few small states, so switching to
            # Cox/AFT does not cause another expensive forest cold load.
            if state.get("kind") == "forest" and state.get("forest_shards"):
                state["forests"] = [joblib.load(self.catalog.verify(s["path"], s["sha256"]))["forest"]
                                    for s in state["forest_shards"]]
            self.cache[path] = state
        if descriptor["sha256"] not in self.cache[path].get("point_model_sha256", []):
            raise ValueError("Cached uncertainty state does not bind the selected point model")
        self.cache.move_to_end(path)
        from court_survival.uncertainty.inference import intervals
        summary, lower, upper = intervals(self.cache[path], x, survival)
        return summary, lower.tolist(), upper.tolist()
