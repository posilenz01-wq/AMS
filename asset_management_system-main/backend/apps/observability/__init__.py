"""
Observability app — process-level OTEL tracing and structured logging bootstrap.

This app has no models. Its sole responsibility is initializing the
OpenTelemetry SDK once, at Django startup, before any request is served.
"""
