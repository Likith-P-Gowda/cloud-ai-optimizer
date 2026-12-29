"""Focused tests for generated data, inference, and recommendations."""

import tempfile
import unittest
from pathlib import Path

from data.generate_dataset import generate_dataset
from models.train_model import train_model
from services.cost_analysis import estimate_cost
from services.optimization import recommend_configuration
from services.prediction import predict_cpu


class CloudOptimizerTests(unittest.TestCase):
    def test_dataset_is_reproducible_and_has_required_features(self):
        first = generate_dataset(100, random_state=9)
        second = generate_dataset(100, random_state=9)
        self.assertEqual(len(first), 100)
        self.assertEqual(list(first.columns), [
            "current_cpu", "ram", "network", "disk",
            "incoming_requests", "previous_cpu", "future_cpu",
        ])
        self.assertTrue(first.equals(second))
        self.assertTrue(first["future_cpu"].between(0, 100).all())

    def test_trained_model_predicts_from_inputs_and_rejects_bad_values(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data_path = root / "data.csv"
            model_path = root / "model.joblib"
            generate_dataset(1200).to_csv(data_path, index=False)
            train_model(data_path, model_path, n_estimators=40)
            low_load = {
                "current_cpu": 10, "ram": 15, "network": 8, "disk": 8,
                "incoming_requests": 100, "previous_cpu": 10,
            }
            high_load = {
                "current_cpu": 95, "ram": 95, "network": 95, "disk": 95,
                "incoming_requests": 10000, "previous_cpu": 95,
            }
            low_prediction = predict_cpu(low_load, str(model_path))
            high_prediction = predict_cpu(high_load, str(model_path))
            self.assertTrue(0 <= low_prediction <= 100)
            self.assertTrue(0 <= high_prediction <= 100)
            self.assertNotEqual(low_prediction, high_prediction)
            for feature, value in high_load.items():
                changed_input = dict(low_load)
                changed_input[feature] = value
                self.assertNotEqual(
                    low_prediction,
                    predict_cpu(changed_input, str(model_path)),
                    f"Changing {feature} should affect the learned prediction.",
                )
            with self.assertRaisesRegex(ValueError, "between 0 and 100"):
                predict_cpu({**low_load, "current_cpu": 120}, str(model_path))

    def test_recommendations_and_cost_estimate_follow_capacity(self):
        current = {"vcpu": 4, "ram_gb": 16, "replicas": 2}
        high = recommend_configuration(91, 90, 8000, current)
        self.assertTrue(high["cpu_increase"])
        self.assertTrue(high["ram_upgrade"])
        self.assertTrue(high["horizontal_scaling"])
        self.assertEqual(high["suggested"]["replicas"], 3)
        low = recommend_configuration(18, 30, 400, current)
        self.assertTrue(low["over_provisioned"])
        self.assertEqual(low["suggested"]["replicas"], 1)
        costs = estimate_cost(current, low["suggested"], {
            "cpu": 18, "ram": 30, "network": 20, "disk": 24,
        })
        self.assertGreater(costs["potential_savings"], 0)
        self.assertLessEqual(costs["efficiency"], 100)


if __name__ == "__main__":
    unittest.main()
