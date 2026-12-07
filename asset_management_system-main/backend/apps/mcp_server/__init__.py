"""
MCP (Model Context Protocol) server for the Asset Management System.

Runs as a separate ASGI process (see backend/mcp_server_asgi.py) from the same
image/codebase as the Django API. It is an OAuth 2.1 *resource server*:
Auth0 (cloud) is the authorization server, this package only validates tokens.

Read apps/mcp_server/README.md before changing anything here.
"""
