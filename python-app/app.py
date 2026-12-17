from concurrent.futures import ThreadPoolExecutor
import math
import os
import socket
import sys
import time
from flask import Flask, jsonify, request
import requests

app = Flask(__name__)


@app.route("/api/info")
def info():
    msg = {
        "hostname": socket.gethostname(),
        "version": "2.0",
    }
    return jsonify(msg)


@app.route("/api/message")
def message():
    msg = {
        "message": "Hello from Python Flask Version 2.0!",
        "application": "Kubernetes homework 2.0",
        "version": "2.0",
    }
    return jsonify(msg)


@app.route("/api/compute")
def compute():
    seconds = request.args.get("seconds", default=1, type=int)
    if seconds < 1:
        seconds = 1
    elif seconds > 15:
        seconds = 15

    start = time.perf_counter()
    elapsed = 0

    number_of_primes = 0
    i = 2
    while elapsed < seconds:
        dividers = 0
        for j in range(1, int(math.sqrt(i)) + 1):
            if i % j == 0:
                dividers += 1

        if dividers == 1:
            number_of_primes += 1

        elapsed = time.perf_counter() - start
        i += 1

    msg = {
        "hostname": socket.gethostname(),
        "execution time": round(elapsed, 2),
        "calculation": "prime numbers",
        "result": number_of_primes,
        "version": "2.0",
    }
    return jsonify(msg)


@app.route("/health")
def health():
    return jsonify(status="OK"), 200


def send_compute_request(target_url, duration):
    try:
        response = requests.get(
            target_url,
            params={"seconds": duration},
            timeout=duration + 10,
        )
        response.raise_for_status()
        data = response.json()
        print(
            f"[OK] Status: {response.status_code} | "
            f"Backend: {data.get('hostname')} | "
            f"Time: {data.get('execution time')}s"
        )
    except Exception as e:
        print(f"[ERROR] Failed to reach backend ({target_url}): {e}")


def run_load_generator():
    backend_url = os.getenv("BACKEND_URL", "http://python-backend:5000").rstrip("/")
    request_interval = float(os.getenv("REQUEST_INTERVAL", "1"))
    compute_duration = int(os.getenv("COMPUTE_DURATION", "5"))
    concurrent_requests = int(os.getenv("CONCURRENT_REQUESTS", "3"))

    target_url = f"{backend_url}/api/compute"
    print(
        f"Starting load generator -> Target: {target_url}, "
        f"Concurrency: {concurrent_requests}, "
        f"Duration: {compute_duration}s, "
        f"Interval: {request_interval}s"
    )

    while True:
        with ThreadPoolExecutor(max_workers=concurrent_requests) as executor:
            futures = [
                executor.submit(send_compute_request, target_url, compute_duration)
                for _ in range(concurrent_requests)
            ]
            for future in futures:
                future.result()

        time.sleep(request_interval)


if __name__ == "__main__":
    mode = os.getenv("APP_MODE", "server")
    if mode == "server":
        app.run(host="0.0.0.0", port=5000)
    elif mode == "load-generator":
        run_load_generator()
    else:
        print(f"Unknown APP_MODE: {mode}")
        sys.exit(1)
