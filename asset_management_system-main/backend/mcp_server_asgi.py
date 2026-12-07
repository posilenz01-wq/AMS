"""
ASGI entrypoint for the MCP server (separate process from the Django API).

    uvicorn mcp_server_asgi:application --host 0.0.0.0 --port 8001

Django is set up here so the MCP tools can reuse models/services.
"""

import os

import dotenv

dotenv.load_dotenv()
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings.development")

import django  # noqa: E402

django.setup()

from apps.mcp_server.server import build_app  # noqa: E402

application = build_app()
