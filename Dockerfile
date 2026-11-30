# One Dockerfile, three images. Pick the flavor with --target:
#   plain     no agent
#   newrelic  New Relic Python agent (newrelic-admin)
#   otel      OpenTelemetry auto-instrumentation (opentelemetry-instrument)
FROM python:3.10-slim-bullseye AS base
WORKDIR /ui
COPY ui/requirements.txt /ui/requirements.txt
RUN pip3 install --no-cache-dir -r requirements.txt
EXPOSE 5300

FROM base AS plain
COPY ui/src/ /ui
CMD ["flask", "run", "--host=0.0.0.0", "-p", "5300"]

FROM base AS newrelic
COPY ui/requirements-newrelic.txt /ui/requirements-newrelic.txt
RUN pip3 install --no-cache-dir -r requirements-newrelic.txt
COPY ui/src/ /ui
ENV NEW_RELIC_APP_NAME=doodle-ui \
    NEW_RELIC_DISTRIBUTED_TRACING_ENABLED=true
CMD ["newrelic-admin", "run-program", "flask", "run", "--host=0.0.0.0", "-p", "5300"]

FROM base AS otel
COPY ui/requirements-otel.txt /ui/requirements-otel.txt
RUN pip3 install --no-cache-dir -r requirements-otel.txt \
 && opentelemetry-bootstrap -a install
COPY ui/src/ /ui
ENV OTEL_PYTHON_LOGGING_AUTO_INSTRUMENTATION_ENABLED=true
CMD ["opentelemetry-instrument", "flask", "run", "--host=0.0.0.0", "-p", "5300"]
