from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import joblib
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler

from app.core.config import settings
from app.ml.inference import MLInferenceService


class ModelArtifactTest(unittest.TestCase):
    def test_versioned_numeric_models_round_trip_through_inference(self):
        measurements = [[1, 40], [2, 60], [8, 240], [9, 250]]
        labels = [0, 0, 1, 1]
        scaler = StandardScaler().fit(measurements)
        scaled = scaler.transform(measurements)
        model = RandomForestClassifier(n_estimators=8, random_state=7).fit(scaled, labels)
        detector = IsolationForest(n_estimators=8, random_state=7).fit(scaled)

        with tempfile.TemporaryDirectory() as directory:
            files = {
                "fraud_classifier": model,
                "anomaly_detector": detector,
                "feature_scaler": scaler,
                "feature_names": ["count", "amount"],
            }
            for name, artifact in files.items():
                joblib.dump(artifact, Path(directory) / f"{name}_v2.joblib")

            with patch.multiple(settings, ML_MODEL_PATH=directory, ML_ARTIFACT_VERSION=2):
                service = MLInferenceService()
                output = service.predict_fraud({"amount": 240, "count": 8})
                self.assertIsNotNone(output)
                self.assertEqual(output["model_version"], 2)
                self.assertAlmostEqual(output["fraud_probability"], model.predict_proba(scaled[2:3])[0, 1])
                self.assertIsNotNone(service.detect_anomaly({"amount": 240, "count": 8}))

            with patch.multiple(settings, ML_MODEL_PATH=directory, ML_ARTIFACT_VERSION=3):
                self.assertFalse(MLInferenceService().is_available())

    def test_unset_version_preserves_legacy_filenames(self):
        with tempfile.TemporaryDirectory() as directory:
            classifier = RandomForestClassifier(n_estimators=2, random_state=7).fit([[1], [9]], [0, 1])
            joblib.dump(classifier, Path(directory) / "fraud_classifier_latest.joblib")
            joblib.dump(["amount"], Path(directory) / "feature_names_latest.joblib")
            with patch.multiple(settings, ML_MODEL_PATH=directory, ML_ARTIFACT_VERSION=None):
                self.assertIsNotNone(MLInferenceService().predict_fraud({"amount": 9}))
