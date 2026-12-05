import json
import math
import os
import signal
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

threshold = float(os.environ["ALERT_THRESHOLD_C"])
version = os.getenv("VERSION", "local")
started = time.monotonic()


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, **body):
        data = json.dumps(dict(body, version=version, pod=socket.gethostname())).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health/live":
            self.reply(200, status="alive", service="devices")
        elif self.path == "/health/ready":
            ready = time.monotonic() - started >= 3
            self.reply(200 if ready else 503, status="ready" if ready else "waiting")
        else:
            self.reply(404, error="unknown path")

    def do_POST(self):
        if self.path != "/readings":
            return self.reply(404, error="unknown path")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                raise ValueError
            reading = json.loads(self.rfile.read(size))
            sensor = reading["sensor_id"]
            value = reading["temperature"]
            if not isinstance(sensor, str) or not sensor.strip():
                raise ValueError
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError
        except (KeyError, ValueError, TypeError, OverflowError):
            return self.reply(400, error="invalid reading")
        self.reply(200, sensor_id=sensor, temperature=value, alert=value >= threshold)


class Server(ThreadingHTTPServer):
    daemon_threads = False

    def get_request(self):
        client, address = super().get_request()
        client.settimeout(5)
        return client, address


def stop(*_):
    print("SIGTERM: draining requests")
    threading.Thread(target=server.shutdown).start()


if __name__ == "__main__":
    with Server(("0.0.0.0", 8083), Handler) as server:
        signal.signal(signal.SIGTERM, stop)
        print("STU_ID=%s STU_VARIANT=%s ALERT_THRESHOLD_C=%s version=%s"
              % (os.environ["STU_ID"], os.environ["STU_VARIANT"], threshold, version))
        server.serve_forever()
    print("Stopped")
