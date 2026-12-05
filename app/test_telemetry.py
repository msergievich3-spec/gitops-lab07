import json
import os
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

with patch.dict(os.environ, {"ALERT_THRESHOLD_C": "60"}):
    from src import main


class TelemetryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = main.Server(("127.0.0.1", 0), main.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def request(self, path, reading=None):
        url = f"http://127.0.0.1:{self.server.server_port}{path}"
        if reading is None:
            return urlopen(url, timeout=5)
        request = Request(url, json.dumps(reading).encode(),
                          headers={"Content-Type": "application/json"})
        return urlopen(request, timeout=5)

    def test_liveness(self):
        with self.request("/health/live") as response:
            payload = json.load(response)
            self.assertEqual(payload["status"], "alive")
            self.assertEqual(payload["version"], main.version)

    def test_readiness(self):
        with patch.object(main, "started", float("inf")):
            with self.assertRaises(HTTPError) as error:
                self.request("/health/ready")
            with error.exception as response:
                self.assertEqual(response.code, 503)
        with patch.object(main, "started", float("-inf")):
            with self.request("/health/ready") as response:
                self.assertEqual(json.load(response)["status"], "ready")

    def test_threshold(self):
        for temperature, expected in [(59.9, False), (60, True), (65, True)]:
            with self.subTest(temperature=temperature):
                with self.request("/readings", {"sensor_id": "lab", "temperature": temperature}) as response:
                    self.assertIs(json.load(response)["alert"], expected)

    def test_invalid_reading(self):
        with self.assertRaises(HTTPError) as error:
            self.request("/readings", {"sensor_id": "lab", "temperature": "hot"})
        with error.exception as response:
            self.assertEqual(response.code, 400)
