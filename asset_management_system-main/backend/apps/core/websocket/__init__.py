"""
Generic WebSocket transport package for the core app — the consumer and
routing shared across the WS-serving apps (currently notifications). Domain
logic (Notification model, payload building, delivery groups) stays in
apps.notifications; this package only owns the connection/consumer plumbing.
"""
