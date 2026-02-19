"""
Vercel Serverless Function: /api/data
Fetches economic series from FRED API, applies YoY/MoM transforms, returns JSON.
FRED_API_KEY is stored as a Vercel environment variable (secret).
"""

import os
import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import urllib.request

FRED_API_KEY = os.environ.get("FRED_API_KEY", "")
FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"

# ── Series definitions with transforms ────────────────────────────────────

SERIES = {
    # Inflation (yoy = year-over-year % change from index levels)
    "CPIAUCSL":       {"transform": "yoy",  "freq": "monthly"},
    "CPILFESL":       {"transform": "yoy",  "freq": "monthly"},
    "PCEPILFE":       {"transform": "yoy",  "freq": "monthly"},
    "PPIFIS":         {"transform": "yoy",  "freq": "monthly"},
    "IR":             {"transform": "yoy",  "freq": "monthly"},
    "T5YIE":          {"transform": "level","freq": "daily"},
    "MICH":           {"transform": "level","freq": "monthly"},
    "CES0500000003":  {"transform": "yoy",  "freq": "monthly"},
    "M2SL":           {"transform": "yoy",  "freq": "monthly"},
    "DCOILWTICO":     {"transform": "level","freq": "daily"},

    # Growth
    "A191RL1Q225SBEA":{"transform": "level","freq": "quarterly"},
    "GDPC1":          {"transform": "yoy",  "freq": "quarterly"},
    "MANEMP":         {"transform": "level","freq": "monthly"},
    "INDPRO":         {"transform": "yoy",  "freq": "monthly"},
    "RSAFS":          {"transform": "yoy",  "freq": "monthly"},
    "PAYEMS":         {"transform": "mom_diff","freq": "monthly"},
    "IC4WSA":         {"transform": "level","freq": "weekly"},
    "PERMIT":         {"transform": "level","freq": "monthly"},
    "HOUST":          {"transform": "level","freq": "monthly"},
    "UMCSENT":        {"transform": "level","freq": "monthly"},
    "SP500":          {"transform": "level","freq": "daily"},
    "FRGSHPUSM649NCIS":{"transform":"level","freq": "monthly"},
    "FRGEXPUSM649NCIS":{"transform":"level","freq": "monthly"},
    "TRUCKD11":       {"transform": "level","freq": "monthly"},

    # Yields & Financial Conditions
    "T10Y2Y":         {"transform": "level","freq": "daily"},
    "T10Y3M":         {"transform": "level","freq": "daily"},
    "DFF":            {"transform": "level","freq": "daily"},
    "MORTGAGE30US":   {"transform": "level","freq": "weekly"},
    "NFCI":           {"transform": "level","freq": "weekly"},
    "BAA10Y":         {"transform": "level","freq": "daily"},

    # Yield curve points
    "DGS1MO":  {"transform":"level","freq":"daily"},
    "DGS3MO":  {"transform":"level","freq":"daily"},
    "DGS6MO":  {"transform":"level","freq":"daily"},
    "DGS1":    {"transform":"level","freq":"daily"},
    "DGS2":    {"transform":"level","freq":"daily"},
    "DGS3":    {"transform":"level","freq":"daily"},
    "DGS5":    {"transform":"level","freq":"daily"},
    "DGS7":    {"transform":"level","freq":"daily"},
    "DGS10":   {"transform":"level","freq":"daily"},
    "DGS20":   {"transform":"level","freq":"daily"},
    "DGS30":   {"transform":"level","freq":"daily"},
}


def fetch_fred(series_id, start_date="2004-01-01"):
    """Fetch one series from FRED."""
    url = f"{FRED_BASE}?series_id={series_id}&api_key={FRED_API_KEY}&file_type=json&observation_start={start_date}&sort_order=asc"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "MacroPulse/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
        points = []
        for obs in data.get("observations", []):
            if obs["value"] != ".":
                try:
                    points.append({"date": obs["date"], "value": float(obs["value"])})
                except (ValueError, KeyError):
                    continue
        return points
    except Exception as e:
        return []


def apply_transform(points, transform, freq):
    """Apply YoY% or MoM diff transforms."""
    if transform == "level" or not points:
        return points

    if transform == "yoy":
        lb = {"quarterly": 4, "monthly": 12, "weekly": 52, "daily": 252}.get(freq, 12)
        result = []
        for i in range(lb, len(points)):
            prev = points[i - lb]["value"]
            curr = points[i]["value"]
            if prev != 0:
                result.append({"date": points[i]["date"], "value": round(((curr - prev) / abs(prev)) * 100, 2)})
        return result

    if transform == "mom_diff":
        return [{"date": points[i]["date"], "value": round(points[i]["value"] - points[i-1]["value"], 1)} for i in range(1, len(points))]

    return points


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if not FRED_API_KEY:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "FRED_API_KEY not set in Vercel environment variables"}).encode())
            return

        # Which series to fetch? Default = all, or pass ?ids=CPIAUCSL,GDPC1
        requested_ids = params.get("ids", [",".join(SERIES.keys())])[0].split(",")
        requested_ids = [sid.strip() for sid in requested_ids if sid.strip() in SERIES]

        result = {}
        for sid in requested_ids:
            meta = SERIES[sid]
            raw = fetch_fred(sid)
            transformed = apply_transform(raw, meta["transform"], meta["freq"])
            result[sid] = {
                "series_id": sid,
                "transform": meta["transform"],
                "count": len(transformed),
                "data": transformed
            }

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        # Cache for 2 hours (most data is daily/monthly, no need to hammer FRED)
        self.send_header("Cache-Control", "public, s-maxage=7200, max-age=3600")
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.end_headers()
