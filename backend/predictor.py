"""Frozen estimator inference. This module has no fitting or training entry point."""
from collections import OrderedDict
from datetime import timedelta
import threading

from .catalog import Catalog
from .domain import PredictionRequest, PROCESS, STAGES, is_traffic, summarize
from .effects import aft_effects, cox_effects
from .uncertainty import Uncertainty


class Predictor:
    """Run one validated profile against the pinned point and interval state."""

    def __init__(self, catalog: Catalog):
        self.catalog = catalog
        catalog.verify_runtime()
        self.cache = OrderedDict()
        self.lock = threading.RLock()
        self.uncertainty = Uncertainty(catalog)

    def load(self, descriptor: dict):
        import joblib
        key = descriptor["path"]
        with self.lock:
            if key in self.cache:
                self.cache.move_to_end(key)
                return self.cache[key][1]
            self.catalog.verify(descriptor["receipt_path"], descriptor["receipt_sha256"])
            path = self.catalog.verify(key, descriptor["sha256"])
            family = descriptor["family"]
            # Evict before loading the next large ensemble, not after its peak allocation.
            cap = 1 if family == "rsf" else 6
            group = [k for k, (kind, _) in self.cache.items() if (kind == "rsf") == (family == "rsf")]
            if len(group) >= cap:
                del self.cache[group[0]]
            model = joblib.load(path)
            self.cache[key] = (family, model)
            return model

    def input_frame(self, request: PredictionRequest):
        import pandas as pd
        court = self.catalog.court(request.court_name)
        training = court["training"].get(str(request.checkpoint))
        if not training:
            raise ValueError("This court is not represented in training at this checkpoint.")
        if is_traffic(request.case_classification) or request.case_classification not in training["classifications"]:
            raise ValueError("This case classification is not represented for the court at this checkpoint.")
        values = {"court_name": request.court_name, "court_type": court["court_type"],
                  "province": training["province"], "court_class": training["court_class"],
                  "case_classification": request.case_classification}
        if request.checkpoint:
            values.update({field: request.process.get(field) for field in PROCESS})
        return pd.DataFrame([values])

    @staticmethod
    def _encode_profile(frame, encoder):
        if encoder is None:
            return None
        # Fitting stored the judge-seat category as a string level. Match by its
        # numeric value while leaving missing seats to the encoder's own rule.
        field = STAGES[0]
        rule = encoder.category_rules_.get(field)
        if rule is not None and frame[field].iloc[0] is not None:
            raw = float(frame[field].iloc[0])
            match = next((level for level in rule["levels"]
                          if level != "__UNKNOWN__" and float(level) == raw), None)
            if match is None:
                raise ValueError("This judge-seat category is unknown to the selected model.")
            frame[field] = match
        if any(encoder.unseen_counts(frame).values()):
            raise ValueError("An input category is unknown to the selected model encoder.")
        return encoder.transform(frame)

    def predict(self, request: PredictionRequest) -> dict:
        import numpy as np
        # Single local inference lane also bounds native forest threads and resident models.
        with self.lock:
            frame = self.input_frame(request)
            descriptor = self.catalog.model(request.family, request.checkpoint, request.window)
            support = descriptor["support"][str(request.window)]
            kind = self.catalog.court(request.court_name)["court_type"]
            for group in ("ALL", kind):
                if not support.get(group, {}).get("available"):
                    reason = support.get(group, {}).get("reason", "no_saved_exact_window_support")
                    raise ValueError(f"The {request.window}-day window is unsupported for {group}: {reason}")
            bundle = self.load(descriptor)
            encoder = bundle.get("encoder")
            x = self._encode_profile(frame, encoder)
            times = np.arange(1, request.window + 1)
            effects, references = [], {}
            if request.family == "loglogistic_aft":
                from court_survival.parametric.models import predict
                fit = bundle["models"][request.window]
                survival = predict(fit, x, times)[0]
                effects = aft_effects(encoder, fit["coefficients"], x)
                parameters = {"alpha": fit["alpha"], "baseline_scale": float(np.exp(fit["baseline"][0])),
                              "baseline_shape": float(np.exp(fit["baseline"][1]))}
            elif request.family == "km":
                fit = bundle["fit"]
                if request.window > max(fit["times"]):
                    raise ValueError("The window exceeds the time support of the saved KM reference.")
                indices = np.searchsorted(fit["times"], times, side="right") - 1
                survival = np.where(indices >= 0, fit["survival"][np.maximum(indices, 0)], 1.)
                parameters = {"reference": "pooled retained development cases; not individualized"}
            else:
                from court_survival.pooled.training import predict_matrix
                fit = bundle["fit"]
                if request.window > max(fit["estimator"].unique_times_):
                    raise ValueError("The window exceeds the time support of the saved model.")
                survival = predict_matrix(fit, request.family, x, times)[0]
                parameters = ({"alpha": float(fit["alpha"]), "l1_ratio": float(fit["l1_ratio"])}
                              if request.family == "cox" else fit["estimator"].get_params())
                if request.family == "cox":
                    path = self.catalog.verify(descriptor["coefficients_path"], descriptor["coefficients_sha256"])
                    effects = cox_effects(path, encoder, x)
            if encoder is not None:
                references = {key: rule["reference"] for key, rule in encoder.category_rules_.items()}
            summary = summarize(times.tolist(), survival.tolist())
            ci, lower, upper = self.uncertainty.predict(descriptor, x,
                survival, request.court_name, request.case_classification)
            summary["confidence_interval"] = ci
            summary["median_total_days"] = (request.checkpoint + summary["median_days"]
                                            if summary["median_days"] is not None else None)
            summary["median_date"] = ((request.registration_date + timedelta(days=summary["median_total_days"])).isoformat()
                                      if request.registration_date and summary["median_total_days"] is not None else None)
            curve = [{"day": 0, "survival": 1.}] + [
                {"day": int(t), "survival": float(s)} for t, s in zip(times, survival)]
            if ci["available"]:
                curve[0].update(lower=1., upper=1.)
                for row, lo, hi in zip(curve[1:], lower, upper):
                    row.update(lower=lo, upper=hi)
            return {"model": {"family": request.family, "checkpoint": request.checkpoint,
                        "window": request.window, "arm": "reference" if request.family == "km" else descriptor["arm"],
                        "sha256": descriptor["sha256"], "parameters": parameters,
                        "exploratory": request.family == "loglogistic_aft"},
                    "court_name": request.court_name, "case_classification": request.case_classification,
                    "curve": curve,
                    "summary": summary, "effects": effects, "references": references,
                    "support": support[kind], "training_cases": self.catalog.court(request.court_name)["training"][str(request.checkpoint)]["n"],
                    "limitations": ["Retrospective reconstructed histories; prospective availability and calendar-period transport unvalidated.",
                        "Missing stage values use frozen encoding; future values never enter the prediction."]}
