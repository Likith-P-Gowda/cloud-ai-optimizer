import unittest

from fastapi.testclient import TestClient

from api.main import app


class CloudPulseApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_and_overview_separate_host_and_synthetic_sources(self):
        health = self.client.get("/api/health")
        overview = self.client.get("/api/overview")

        self.assertEqual(health.status_code, 200)
        self.assertEqual(overview.status_code, 200)
        payload = overview.json()
        self.assertEqual(payload["hardware"]["source"], "REAL local computer")
        self.assertEqual(payload["workload"]["source"], "SIMULATED generated workload dataset")
        self.assertIn("Random Forest", payload["prediction"]["source"])
        self.assertEqual(payload["model_dataset_rows"], 6000)

    def test_prediction_uses_user_inputs_and_validates_bounds(self):
        base = {
            "current_cpu": 42,
            "ram": 55,
            "network": 38,
            "disk": 36,
            "incoming_requests": 1800,
            "previous_cpu": 39,
        }
        first = self.client.post("/api/predictions", json=base)
        changed = self.client.post(
            "/api/predictions",
            json={**base, "incoming_requests": 1_000_000},
        )
        invalid = self.client.post(
            "/api/predictions",
            json={**base, "current_cpu": 101},
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(changed.status_code, 200)
        self.assertNotEqual(
            first.json()["predicted_cpu"], changed.json()["predicted_cpu"]
        )
        self.assertEqual(invalid.status_code, 422)

    def test_real_monitoring_history_and_insights_are_explicitly_sourced(self):
        monitoring = self.client.get("/api/monitoring")
        insights = self.client.get("/api/insights")

        self.assertEqual(monitoring.status_code, 200)
        self.assertEqual(monitoring.json()["source"], "REAL local computer")
        self.assertIn("No real cloud connection configured", monitoring.json()["cloud_status"])
        self.assertGreaterEqual(monitoring.json()["sample"]["cpu_utilization_percent"], 0)
        self.assertIn("no LLM", insights.json()["engine"])
        self.assertIsInstance(insights.json()["insights"], list)

    def test_manual_compatibility_and_model_filters(self):
        profile = {
            "source": "MANUAL user-provided hardware profile",
            "cpu_name": "Test CPU",
            "cpu_cores": 8,
            "cpu_threads": 16,
            "total_ram_gb": 32,
            "available_ram_gb": 24,
            "total_storage_gb": 1000,
            "available_storage_gb": 500,
            "operating_system": "Test OS",
            "gpu_name": "Test GPU",
            "gpu_total_vram_gb": 16,
            "gpu_free_vram_gb": 12,
        }
        response = self.client.post(
            "/api/models/recommend",
            json={
                "hardware": profile,
                "categories": ["Coding"],
                "search": "qwen",
                "context_tokens": 4096,
                "maximum_parameters_b": 8,
                "sort": "smallest",
            },
        )
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertTrue(result["models"])
        self.assertTrue(all("Coding" in item["categories"] for item in result["models"]))
        self.assertTrue(all("qwen" in item["name"].lower() for item in result["models"]))
        self.assertEqual(result["hardware"]["source"], "MANUAL user-provided hardware profile")

    def test_configuration_recommendation_scales_from_user_scenario(self):
        response = self.client.post(
            "/api/configuration",
            json={
                "predicted_cpu": 92,
                "ram": 88,
                "incoming_requests": 6500,
            },
        )
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["suggested"]["vcpu"], 6)
        self.assertEqual(result["suggested"]["ram_gb"], 24)
        self.assertEqual(result["suggested"]["replicas"], 3)
        self.assertEqual(result["source"], "Rule-based simulated capacity guidance")

    def test_simulated_costs_are_dataset_derived_and_cloudwatch_requires_valid_input(self):
        costs = self.client.get("/api/costs")
        invalid_cloudwatch = self.client.post(
            "/api/cloudwatch",
            json={"region": "", "instance_id": "not-an-instance"},
        )
        self.assertEqual(costs.status_code, 200)
        self.assertIn("not billing data", costs.json()["source"])
        self.assertEqual(len(costs.json()["history"]), 36)
        self.assertEqual(invalid_cloudwatch.status_code, 422)


if __name__ == "__main__":
    unittest.main()
