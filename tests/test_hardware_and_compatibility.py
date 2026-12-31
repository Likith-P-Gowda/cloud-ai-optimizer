"""Tests for real-host monitoring fallbacks and compatibility estimates."""

import unittest
from unittest.mock import patch
from urllib.error import URLError

from services.cloud_monitoring import fetch_cloudwatch_cpu
from services.hardware_monitor import _network_rates, _nvidia_metrics, detect_hardware
from services.model_compatibility import (
    MODEL_CATALOG,
    analyze_compatibility,
    estimate_requirements,
    recommend_models,
)


class HardwareMonitoringTests(unittest.TestCase):
    def test_detect_hardware_returns_real_host_values_without_gpu_assumptions(self):
        snapshot = detect_hardware()
        self.assertEqual(snapshot["source"], "REAL local computer")
        self.assertGreaterEqual(snapshot["cpu_cores"], 1)
        self.assertGreaterEqual(snapshot["cpu_threads"], snapshot["cpu_cores"])
        self.assertGreater(snapshot["total_ram_gb"], 0)
        self.assertGreater(snapshot["total_storage_gb"], 0)
        self.assertGreaterEqual(snapshot["cpu_utilization_percent"], 0)
        self.assertLessEqual(snapshot["cpu_utilization_percent"], 100)
        self.assertIn("gpu_name", snapshot)

    def test_missing_nvidia_driver_is_reported_without_error(self):
        with patch("services.hardware_monitor.shutil.which", return_value=None):
            gpu = _nvidia_metrics()
        self.assertIsNone(gpu["gpu_name"])
        self.assertIsNone(gpu["gpu_free_vram_gb"])
        self.assertIn("unavailable", gpu["gpu_status"].lower())

    def test_missing_psutil_is_reported_and_cloudwatch_validates_before_connecting(self):
        with patch("services.hardware_monitor.psutil", None):
            with self.assertRaisesRegex(RuntimeError, "psutil is not installed"):
                detect_hardware()
        with self.assertRaisesRegex(ValueError, "AWS region"):
            fetch_cloudwatch_cpu("", "i-test")
        with self.assertRaisesRegex(ValueError, "instance ID"):
            fetch_cloudwatch_cpu("us-east-1", "not-an-instance")

    def test_network_throughput_uses_real_counter_deltas(self):
        import services.hardware_monitor as hardware_monitor

        previous_sample = hardware_monitor._network_sample
        hardware_monitor._network_sample = None
        try:
            with patch(
                "services.hardware_monitor.time.monotonic",
                side_effect=[100.0, 102.0, 104.0, 106.0],
            ):
                initial = _network_rates(1_000_000, 2_000_000)
                measured = _network_rates(3_000_000, 4_000_000)
                reset = _network_rates(1, 1)
                resampled = _network_rates(1, 1)
            self.assertIsNone(initial["network_upload_mbps"])
            self.assertEqual(measured["network_upload_mbps"], 8.0)
            self.assertEqual(measured["network_download_mbps"], 8.0)
            self.assertIsNone(reset["network_upload_mbps"])
            self.assertIsNone(reset["network_download_mbps"])
            self.assertEqual(resampled["network_upload_mbps"], 0.0)
            self.assertEqual(resampled["network_download_mbps"], 0.0)
        finally:
            hardware_monitor._network_sample = previous_sample


class ModelCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.small_model = next(
            item for item in MODEL_CATALOG if item["name"] == "Qwen 2.5 0.5B Instruct"
        )
        self.large_model = next(
            item for item in MODEL_CATALOG if item["name"] == "Qwen 2.5 7B Instruct"
        )
        self.capable_gpu = {
            "cpu_cores": 8,
            "available_ram_gb": 24,
            "available_storage_gb": 100,
            "gpu_name": "Test GPU",
            "gpu_free_vram_gb": 16,
        }

    def test_fits_including_context_kv_cache_and_runtime_reserve(self):
        result = analyze_compatibility(self.small_model, self.capable_gpu, 8192)
        self.assertEqual(result["fit"], "Excellent Fit")
        self.assertGreater(result["vram_gb"], result["weight_memory_gb"])
        self.assertGreater(result["ram_gb"], result["weight_memory_gb"])
        self.assertEqual(result["recommended_context"], 8192)

    def test_context_length_increases_memory_estimates(self):
        short = estimate_requirements(self.small_model, 2048)
        long = estimate_requirements(self.small_model, 32768)
        self.assertGreater(long["kv_cache_gb"], short["kv_cache_gb"])
        self.assertGreater(long["vram_gb"], short["vram_gb"])

    def test_low_vram_can_be_offloaded_but_insufficient_disk_is_not_recommended(self):
        constrained_gpu = {
            **self.capable_gpu,
            "gpu_free_vram_gb": 4,
            "available_ram_gb": 16,
        }
        result = analyze_compatibility(self.large_model, constrained_gpu, 8192)
        self.assertEqual(result["fit"], "Possible with CPU Offloading")
        self.assertIn("offload", result["gpu_mode"].lower())

        no_storage = {**self.capable_gpu, "available_storage_gb": 0.1}
        result = analyze_compatibility(self.small_model, no_storage, 8192)
        self.assertEqual(result["fit"], "Not Recommended")
        self.assertFalse(result["disk_fits"])

    def test_cpu_only_and_filter_sort_behavior(self):
        cpu_only = {
            "cpu_cores": 8,
            "available_ram_gb": 16,
            "available_storage_gb": 40,
            "gpu_name": None,
            "gpu_free_vram_gb": None,
        }
        result = analyze_compatibility(self.small_model, cpu_only, 4096)
        self.assertEqual(result["fit"], "Good Fit")
        self.assertIn("CPU inference", result["gpu_mode"])
        recommendations = recommend_models(
            cpu_only, categories=["Coding"], cpu_friendly_only=True
        )
        self.assertTrue(recommendations)
        self.assertTrue(all("Coding" in item["categories"] for item in recommendations))
        self.assertEqual(
            recommendations,
            sorted(
                recommendations,
                key=lambda item: (
                    item["fit_rank"], item["download_gb"], item["parameters_b"]
                ),
            ),
        )

    def test_invalid_context_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "positive"):
            analyze_compatibility(self.small_model, self.capable_gpu, 0)


class OllamaIntegrationTests(unittest.TestCase):
    def test_unavailable_local_ollama_api_is_a_nonfatal_status(self):
        from services.ollama import get_installed_models

        with patch("services.ollama.urlopen", side_effect=URLError("not running")) as request:
            result = get_installed_models()
        self.assertFalse(result["available"])
        self.assertEqual(result["models"], [])
        self.assertIn("127.0.0.1:11434", result["message"])
        request.assert_called_once()


if __name__ == "__main__":
    unittest.main()
