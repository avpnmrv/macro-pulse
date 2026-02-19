"""
Vercel Serverless Function: /api/curve
Returns current yield curve + 1 year ago for the yield curve chart.
"""

import os
import json
from http.server import BaseHTTPRequestHandler
import urllib.request

FRED_API_KEY = os.environ.get("FRED_API_KEY", "")
FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"

CURVE_IDS = ["DGS1MO","DGS3MO","DGS6MO","DGS1","DGS2","DGS3","DGS5","DGS7","DGS10","DGS20","DGS30"]
LABELS =    ["1M","3M","6M","1Y","2Y","3Y","5Y","7Y","10Y","20Y","30Y"]
MONTHS =    [1,3,6,12,24,36,60,84,120,240,360]

def fetch_fred(series_id):
    url = f"{FRED_BASE}?series_id={series_id}&api_key={FRED_API_KEY}&file_type=json&sort_order=desc&limit=300"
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
    except:
        return []


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if not FRED_API_KEY:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "FRED_API_KEY not set"}).encode())
            return

        now_curve = []
        ago_curve = []

        for sid, label, m in zip(CURVE_IDS, LABELS, MONTHS):
            points = fetch_fred(sid)
            if points:
                # points are desc order (newest first)
                now_curve.append({"label": label, "months": m, "rate": points[0]["value"]})
                ago_idx = min(252, len(points) - 1)
                ago_curve.append({"label": label, "months": m, "rate": points[ago_idx]["value"]})

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "public, s-maxage=7200, max-age=3600")
        self.end_headers()
        self.wfile.write(json.dumps({"now": now_curve, "one_year_ago": ago_curve}).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
