#!/usr/bin/env python3
"""
Blue Rhine — SeaRates API Connection Tester
============================================
Run this in PuTTY to verify SeaRates API is working correctly.

USAGE:
    python3 test_searates.py
"""

import requests, json, re, sys
from datetime import datetime

# ════════════════════════════════════════════════════════════════════
# CONFIGURATION — paste your real values here
# ════════════════════════════════════════════════════════════════════
SEARATES_API_KEY = "K-A0801312-5153-4366-8EAF-650D38AF7414"
SEARATES_API_URL = "https://tracking.searates.com/tracking"

# Real BL numbers and containers from your shipments to test with
TEST_BL_NUMBERS = [
    "HQDJEA2600582",
    "HSHJEA2600530",
    "KJSNSAJEA260201066",
]

TEST_CONTAINERS = [
    "WHSU6876580",
    "ESDU4254941",
    "DPWU9078758",
]


# ════════════════════════════════════════════════════════════════════
# HELPERS
# ════════════════════════════════════════════════════════════════════

def print_line(char="=", width=60):
    print(char * width)

def print_header(title):
    print_line()
    print(f"  {title}")
    print_line()

def ok(msg):  print(f"  ✅  {msg}")
def fail(msg): print(f"  ❌  {msg}")
def warn(msg): print(f"  ⚠️   {msg}")
def info(msg): print(f"  ℹ️   {msg}")


# ════════════════════════════════════════════════════════════════════
# TEST 1 — Check requests library installed
# ════════════════════════════════════════════════════════════════════
def test_imports():
    print_header("TEST 1: Python libraries")
    try:
        import requests
        ok(f"requests installed — version {requests.__version__}")
        return True
    except ImportError:
        fail("requests not installed")
        print("       Fix: pip3 install requests")
        return False


# ════════════════════════════════════════════════════════════════════
# TEST 2 — Check API key is set
# ════════════════════════════════════════════════════════════════════
def test_api_key():
    print_header("TEST 2: API Key Check")
    if not SEARATES_API_KEY or SEARATES_API_KEY == "YOUR_KEY_HERE":
        fail("SEARATES_API_KEY is not set")
        print("       Fix: Edit this file and set SEARATES_API_KEY")
        return False
    ok(f"API key present: {SEARATES_API_KEY[:8]}...{SEARATES_API_KEY[-4:]}")
    return True


# ════════════════════════════════════════════════════════════════════
# TEST 3 — Check internet connectivity
# ════════════════════════════════════════════════════════════════════
def test_connectivity():
    print_header("TEST 3: Internet Connectivity")
    try:
        r = requests.get("https://www.google.com", timeout=10)
        ok(f"Internet reachable (HTTP {r.status_code})")
        return True
    except Exception as e:
        fail(f"No internet access: {e}")
        return False


# ════════════════════════════════════════════════════════════════════
# TEST 4 — Check SeaRates API host is reachable
# ════════════════════════════════════════════════════════════════════
def test_host_reachable():
    print_header("TEST 4: SeaRates Host Reachable")
    try:
        r = requests.get(
            "https://tracking.searates.com",
            timeout=10,
            allow_redirects=True
        )
        ok(f"tracking.searates.com reachable (HTTP {r.status_code})")
        return True
    except Exception as e:
        fail(f"Cannot reach tracking.searates.com: {e}")
        return False


# ════════════════════════════════════════════════════════════════════
# TEST 5 — Raw API call (show full response)
# ════════════════════════════════════════════════════════════════════
def test_raw_api_call():
    print_header("TEST 5: Raw API Call (Full Response)")

    headers = {
        "Authorization": f"Bearer {SEARATES_API_KEY}",
        "Accept":        "application/json",
        "Content-Type":  "application/json"
    }
    params = {
        "number":  TEST_BL_NUMBERS[0],
        "type":    "bl",
        "sealine": "AUTO"
    }

    info(f"URL     : {SEARATES_API_URL}")
    info(f"BL      : {TEST_BL_NUMBERS[0]}")
    info(f"Headers : Authorization: Bearer {SEARATES_API_KEY[:8]}...")
    info(f"Params  : {params}")
    print()

    try:
        r = requests.get(
            SEARATES_API_URL,
            headers=headers,
            params=params,
            timeout=30
        )

        print(f"  HTTP Status   : {r.status_code}")
        print(f"  Response Size : {len(r.content)} bytes")
        print(f"  Content-Type  : {r.headers.get('Content-Type','N/A')}")
        print()

        if r.status_code == 401:
            fail("HTTP 401 — Invalid API key")
            print("       Fix: Check your SEARATES_API_KEY is correct")
            return False

        if r.status_code == 403:
            fail("HTTP 403 — API key lacks tracking permission")
            print("       Fix: Contact SeaRates support to enable tracking")
            return False

        if r.status_code == 429:
            fail("HTTP 429 — Rate limit exceeded")
            print("       Fix: Wait and try again later")
            return False

        if not r.content or not r.text.strip():
            fail("Empty response body (0 bytes)")
            print("       This means SeaRates found no data for this BL")
            print("       Try a different BL number in TEST_BL_NUMBERS")
            return False

        # Try to parse JSON
        try:
            data = r.json()
            ok(f"Valid JSON received")
            print()
            print("  ── Response Structure ──────────────────────────────")
            print(f"  Top-level keys : {list(data.keys()) if isinstance(data, dict) else type(data).__name__}")

            if isinstance(data, dict):
                metadata = data.get("metadata", {})
                locations = data.get("locations", [])
                events    = data.get("events", [])
                containers = data.get("containers", [])

                print(f"  metadata       : {metadata}")
                print(f"  locations      : {len(locations)} item(s)")
                print(f"  events         : {len(events)} event(s)")
                print(f"  containers     : {len(containers)} container(s)")

                if events and isinstance(events, list):
                    print()
                    print("  ── Last 3 Events ───────────────────────────────")
                    for evt in events[-3:]:
                        if isinstance(evt, dict):
                            print(f"    • {evt.get('date','?')[:10]}  "
                                  f"{evt.get('description','?')}")

                if containers and isinstance(containers, list):
                    print()
                    print("  ── Container Info ──────────────────────────────")
                    for c in containers[:2]:
                        if isinstance(c, dict):
                            print(f"    ETA    : {c.get('eta','N/A')}")
                            print(f"    Arrived: {c.get('arrived_date','N/A')}")

            print()
            print("  ── Full Raw JSON (first 1000 chars) ────────────────")
            print("  " + json.dumps(data, indent=2)[:1000])
            return True

        except ValueError:
            warn("Response is not JSON")
            print(f"  Raw response: {r.text[:500]}")
            return False

    except requests.exceptions.Timeout:
        fail("Request timed out (30s)")
        return False
    except Exception as e:
        fail(f"Exception: {e}")
        return False


# ════════════════════════════════════════════════════════════════════
# TEST 6 — Track all test BL numbers
# ════════════════════════════════════════════════════════════════════
def test_multiple_bls():
    print_header("TEST 6: Multiple B/L Lookups")

    headers = {
        "Authorization": f"Bearer {SEARATES_API_KEY}",
        "Accept":        "application/json"
    }

    results = {"success": 0, "empty": 0, "error": 0}

    for bl in TEST_BL_NUMBERS:
        params = {"number": bl, "type": "bl", "sealine": "AUTO"}
        try:
            r = requests.get(SEARATES_API_URL, headers=headers,
                             params=params, timeout=20)
            if r.status_code == 200 and r.text.strip():
                data = r.json()
                events = len(data.get("events", []))
                status = data.get("metadata", {}).get("status", "?")
                ok(f"BL {bl:<25} → status: {status}, events: {events}")
                results["success"] += 1
            elif not r.text.strip():
                warn(f"BL {bl:<25} → empty response (no data)")
                results["empty"] += 1
            else:
                fail(f"BL {bl:<25} → HTTP {r.status_code}")
                results["error"] += 1
        except Exception as e:
            fail(f"BL {bl:<25} → error: {e}")
            results["error"] += 1

        import time; time.sleep(1)

    print()
    info(f"Results — Success: {results['success']} | "
         f"Empty: {results['empty']} | Error: {results['error']}")
    return results["success"] > 0


# ════════════════════════════════════════════════════════════════════
# TEST 7 — Track all test container numbers
# ════════════════════════════════════════════════════════════════════
def test_multiple_containers():
    print_header("TEST 7: Multiple Container Lookups")

    headers = {
        "Authorization": f"Bearer {SEARATES_API_KEY}",
        "Accept":        "application/json"
    }

    results = {"success": 0, "empty": 0, "error": 0}

    for cno in TEST_CONTAINERS:
        # Validate format first
        if not re.match(r'^[A-Z]{4}\d{7}$', cno):
            warn(f"Container {cno:<15} → invalid format (skipped)")
            continue

        params = {"number": cno, "type": "container", "sealine": "AUTO"}
        try:
            r = requests.get(SEARATES_API_URL, headers=headers,
                             params=params, timeout=20)
            if r.status_code == 200 and r.text.strip():
                data = r.json()
                events = len(data.get("events", []))
                status = data.get("metadata", {}).get("status", "?")
                ok(f"Container {cno:<15} → status: {status}, events: {events}")
                results["success"] += 1
            elif not r.text.strip():
                warn(f"Container {cno:<15} → empty response (no data)")
                results["empty"] += 1
            else:
                fail(f"Container {cno:<15} → HTTP {r.status_code}")
                results["error"] += 1
        except Exception as e:
            fail(f"Container {cno:<15} → error: {e}")
            results["error"] += 1

        import time; time.sleep(1)

    print()
    info(f"Results — Success: {results['success']} | "
         f"Empty: {results['empty']} | Error: {results['error']}")
    return results["success"] > 0


# ════════════════════════════════════════════════════════════════════
# MAIN — Run all tests
# ════════════════════════════════════════════════════════════════════
def main():
    print()
    print("🔷" * 30)
    print("   Blue Rhine — SeaRates API Tester")
    print(f"   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("🔷" * 30)
    print()

    results = {}

    results["imports"]      = test_imports()
    results["api_key"]      = test_api_key()
    results["connectivity"] = test_connectivity()
    results["host"]         = test_host_reachable()

    if not all([results["imports"], results["api_key"],
                results["connectivity"], results["host"]]):
        print()
        fail("Basic checks failed — fix above errors before continuing")
        sys.exit(1)

    results["raw_api"]    = test_raw_api_call()
    results["multi_bl"]   = test_multiple_bls()
    results["multi_cont"] = test_multiple_containers()

    # ── Final Summary ─────────────────────────────────────
    print_line()
    print("  FINAL SUMMARY")
    print_line()

    labels = {
        "imports":      "Python libraries",
        "api_key":      "API key present",
        "connectivity": "Internet access",
        "host":         "SeaRates host reachable",
        "raw_api":      "Raw API call",
        "multi_bl":     "B/L number tracking",
        "multi_cont":   "Container tracking",
    }

    passed = 0
    for key, label in labels.items():
        status = results.get(key, False)
        icon   = "✅" if status else "❌"
        print(f"  {icon}  {label}")
        if status:
            passed += 1

    print()
    total = len(labels)
    print(f"  Result: {passed}/{total} tests passed")

    if passed == total:
        print()
        print("  🎉 All tests passed!")
        print("  ✅ SeaRates API is fully working")
        print("  ✅ bl_sync.py will track live shipments correctly")
    elif results.get("raw_api"):
        print()
        print("  ⚠️  API works but some BL/containers returned no data")
        print("  This is normal if those shipments are old or not in SeaRates DB")
        print("  ✅ bl_sync.py will work for shipments SeaRates can track")
    else:
        print()
        print("  ❌ SeaRates API is NOT working correctly")
        print("  Fix the failed tests above before running bl_sync.py")

    print()


if __name__ == "__main__":
    main()
