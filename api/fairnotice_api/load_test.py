"""Load test for FairNotice receipt generation.

Usage:
    python -m fairnotice_api.load_test --url http://127.0.0.1:8000 --api-key dev-key-1 --requests 1000 --concurrency 50

Targets the Sprint 19 definition of done: receipt generation completes in
under 30 seconds at expected pilot volume with a warm ruleset cache. The script
reports:
- Total elapsed time
- Successful / failed requests
- Mean, p95, and max latency
- Throughput (receipts per second)
- Optional pre/post health metrics including cache hit rate
"""

from __future__ import annotations

import argparse
import concurrent.futures
import statistics
import time
import urllib.request
import json


def _build_payload(jurisdiction: str, life_event: str) -> bytes:
    base = {
        "jurisdiction": jurisdiction,
        "life_event": life_event,
        "separation_date": "2026-06-15",
        "employer_size": 450,
        "separation_type": "involuntary",
        "household_size": 3,
        "monthly_income": 0,
        "current_health_coverage": True,
        "has_401k": False,
        "language_preference": "en",
    }
    if life_event == "hiring_first_employee":
        base = {
            "jurisdiction": jurisdiction,
            "life_event": life_event,
            "separation_date": "2026-08-01",
            "employer_size": 1,
            "language_preference": "en",
        }
    return json.dumps(base).encode("utf-8")


def _make_request(url: str, api_key: str, payload: bytes) -> tuple[float, bool, str]:
    req = urllib.request.Request(
        f"{url}/answers",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-API-Key": api_key,
        },
        method="POST",
    )

    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            resp.read()
        elapsed = time.perf_counter() - start
        return elapsed, True, ""
    except Exception as exc:  # noqa: BLE001
        elapsed = time.perf_counter() - start
        return elapsed, False, str(exc)


def _fetch_health(url: str) -> dict | None:
    try:
        with urllib.request.urlopen(f"{url}/health", timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:  # noqa: BLE001
        return None


def _print_health(label: str, health: dict | None) -> None:
    print(f"\n{label}")
    if health is None:
        print("  (health endpoint unavailable)")
        return
    print(f"  status: {health.get('status')}")
    print(f"  uptime_seconds: {health.get('uptime_seconds')}")
    print(f"  receipt_count: {health.get('receipt_count')}")
    print(f"  supported_combinations: {health.get('supported_combinations')}")
    cache = health.get("cache") or {}
    print(
        f"  cache: {cache.get('hits', 0)} hits / {cache.get('misses', 0)} misses "
        f"(rate {cache.get('hit_rate', 0.0):.2f}, entries {cache.get('entries', 0)})"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="FairNotice receipt generation load test")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--api-key", default="dev-key-1")
    parser.add_argument("--requests", type=int, default=1000)
    parser.add_argument("--concurrency", type=int, default=50)
    parser.add_argument(
        "--jurisdiction", default="OH", help="Jurisdiction for generated receipts"
    )
    parser.add_argument(
        "--life-event",
        default="involuntary_job_loss",
        help="Life event for generated receipts",
    )
    parser.add_argument(
        "--check-health",
        action="store_true",
        help="Query /health before and after the load test",
    )
    args = parser.parse_args()

    payload = _build_payload(args.jurisdiction, args.life_event)

    if args.check_health:
        _print_health("Health before load test:", _fetch_health(args.url))

    print(
        f"Starting load test: {args.requests} {args.life_event} requests "
        f"at concurrency {args.concurrency}"
    )
    overall_start = time.perf_counter()

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = [
            executor.submit(_make_request, args.url, args.api_key, payload)
            for _ in range(args.requests)
        ]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]

    total_time = time.perf_counter() - overall_start
    latencies = [r[0] for r in results]
    successes = sum(1 for r in results if r[1])
    failures = [r[2] for r in results if not r[1]]

    print(f"\nCompleted in {total_time:.2f}s")
    print(f"Success: {successes}/{args.requests}")
    print(f"Failures: {args.requests - successes}")
    print(f"Throughput: {successes / total_time:.2f} receipts/s")
    if latencies:
        print(f"Mean latency: {statistics.mean(latencies):.3f}s")
        print(f"p95 latency: {statistics.quantiles(latencies, n=20)[18]:.3f}s")
        print(f"Max latency: {max(latencies):.3f}s")

    if failures:
        print("\nFirst 5 failure reasons:")
        for reason in failures[:5]:
            print(f"  - {reason}")

    if args.check_health:
        _print_health("Health after load test:", _fetch_health(args.url))

    target_seconds = 30.0
    if total_time <= target_seconds and successes == args.requests:
        print(f"\nPASS: all receipts generated within {target_seconds}s target")
    else:
        print(f"\nFAIL: did not meet {target_seconds}s target or had errors")


if __name__ == "__main__":
    main()
