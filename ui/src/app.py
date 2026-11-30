import os
import secrets
import time
import logging
import requests
from flask import Flask, jsonify, request, send_from_directory, Response

# Instrumentation (New Relic / OpenTelemetry) is added by the Docker target, not here.
logging.basicConfig(level=logging.INFO)
log = logging.getLogger('ui')
log.setLevel(logging.INFO)

app = Flask(__name__, static_folder="static", static_url_path="/static")

URLS = {
    "frontend":     os.environ.get("FRONTEND_URL",     "http://frontend:5000"),
    "hello":        os.environ.get("HELLO_URL",        "http://hello:5001"),
    "weather":      os.environ.get("WEATHER_URL",      "http://weather:5100"),
    "weather-java": os.environ.get("WEATHER_JAVA_URL", "http://weather-java:5100"),
    "loadgen":      os.environ.get("LOADGEN_URL",      "http://loadgen:5200"),
}
NR_TRACE_URL    = os.environ.get("NR_TRACE_URL", "")
BROWSER_SNIPPET = os.environ.get("BROWSER_SNIPPET", "")
TIMEOUT = float(os.environ.get("UI_TIMEOUT", "70"))  # hello can sleep; weather can lock for 30s
# Seed data in supreme-doodle/k8s/base/mysql/initdb.sql
STATIONS = [s.strip() for s in os.environ.get(
    "STATIONS", "KSEA,KSFO,KPHX,KDEN,KORD,KMIA,KJFK,KATL,PANC,CYYZ,MMMX,EGLL,LFPG,EDDB").split(",")]
CONFIGURABLE = ["frontend", "hello", "weather", "weather-java"]


def trace_headers():
    """Use the browser's traceparent if present, else start a new trace here."""
    tp = request.headers.get("traceparent")
    if not tp:
        tp = f"00-{secrets.token_hex(16)}-{secrets.token_hex(8)}-01"
    return tp, tp.split("-")[1]


@app.route("/")
def index():
    html = open(os.path.join(app.static_folder, "index.html")).read()
    html = html.replace("<!--BROWSER_SNIPPET-->", BROWSER_SNIPPET)
    html = html.replace("__NR_TRACE_URL__", NR_TRACE_URL)
    return Response(html, mimetype="text/html")


@app.route("/api/hello")
def api_hello():
    tp, trace_id = trace_headers()
    t0 = time.time()
    try:
        r = requests.get(URLS["frontend"], headers={"traceparent": tp}, timeout=TIMEOUT)
        out = {"status": r.status_code, "body": r.text,
               "world": r.headers.get("X-Doodle-World", "?"),
               "path": r.headers.get("X-Doodle-Hello-Path", "?")}
    except Exception as e:
        out = {"status": 0, "body": repr(e), "world": "?", "path": "error"}
    out.update(ms=int((time.time() - t0) * 1000), traceId=trace_id)
    log.info("hello -> %s in %sms trace=%s", out["status"], out["ms"], trace_id)
    return jsonify(out)


@app.route("/api/stations")
def api_stations():
    return jsonify(STATIONS)


@app.route("/api/weather")
def api_weather():
    impl = "weather-java" if request.args.get("impl") == "java" else "weather"
    params = {}
    if request.args.get("station"):
        params["station"] = request.args["station"]
    if request.args.get("slow") == "true":
        params["slow"] = "true"
    tp, trace_id = trace_headers()
    t0 = time.time()
    try:
        r = requests.get(URLS[impl] + "/weatherforecast", params=params,
                         headers={"traceparent": tp}, timeout=TIMEOUT)
        try:
            body = r.json()
        except ValueError:
            body = r.text
        out = {"status": r.status_code, "body": body}
    except Exception as e:
        out = {"status": 0, "body": repr(e)}
    out.update(ms=int((time.time() - t0) * 1000), traceId=trace_id, impl=impl)
    return jsonify(out)


@app.route("/api/config")
def api_config():
    out = {}
    for svc in CONFIGURABLE:
        try:
            out[svc] = requests.get(URLS[svc] + "/admin/config", timeout=3).json()
        except Exception:
            out[svc] = None  # not running / not wired
    return jsonify(out)


@app.route("/api/config/<svc>", methods=["POST"])
def api_config_set(svc):
    if svc not in CONFIGURABLE:
        return jsonify({"error": "unknown service"}), 404
    try:
        r = requests.post(URLS[svc] + "/admin/config", json=request.get_json(silent=True) or {}, timeout=5)
        return jsonify(r.json()), r.status_code
    except Exception as e:
        return jsonify({"error": repr(e)}), 502


@app.route("/api/loadgen", methods=["GET", "POST"])
def api_loadgen():
    try:
        if request.method == "POST":
            r = requests.post(URLS["loadgen"], json=request.get_json(silent=True) or {}, timeout=5)
        else:
            r = requests.get(URLS["loadgen"], timeout=3)
        return jsonify(r.json())
    except Exception:
        return jsonify(None)
