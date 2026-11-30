# Doodle UI

Browser demo UI for Supreme Doodle. A small Flask app serving one static page plus a thin `/api/*`
proxy to the other services (so the browser needs no CORS and no direct access to them).

- **Say Hello**: calls `frontend`, shows status, latency, which world/path was used, and the trace ID.
- **Weather lookup**: calls `weather` (.NET) or `weather-java` directly; pick a station, force the slow query.
- **Fault injection**: sliders that POST to each service's `/admin/config` (in-memory, reset on restart).
- **Load generator**: start/stop, rate, and recent results via loadgen's control port.
- **Recent requests**: this browser's requests, each with a trace link.

The browser generates a W3C `traceparent` per request and the UI forwards it, so the trace starts in the browser.

## Env

| Var | Default |
|---|---|
| `FRONTEND_URL` | `http://frontend:5000` |
| `HELLO_URL` | `http://hello:5001` |
| `WEATHER_URL` / `WEATHER_JAVA_URL` | `http://weather:5100` / `http://weather-java:5100` |
| `LOADGEN_URL` | `http://loadgen:5200` |
| `NR_TRACE_URL` | unset. Link template for a trace, e.g. `https://one.newrelic.com/...{trace_id}...`. Without it the trace ID is shown with a copy button. |
| `BROWSER_SNIPPET` | unset. Raw New Relic Browser agent `<script>` snippet, injected in `<head>`. |
