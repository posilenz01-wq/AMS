"""Smoke-test + identity tools (read-only; no tenant data beyond the caller's own profile)."""

import re
from typing import Literal

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations

from apps.mcp_server.rest_bridge import call_view, label, pick
from apps.mcp_server.runtime import run_as_user

_READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)


def register(mcp: FastMCP) -> None:
    @mcp.tool(annotations=_READ_ONLY)
    async def ping() -> str:
        """Health check. Returns 'pong' if the MCP server is reachable and you are authenticated."""
        return "pong"

    @mcp.tool(annotations=_READ_ONLY)
    async def whoami(
        include: list[Literal["profile", "roles", "permissions"]] | None = None,
        can: list[str] | None = None,
    ) -> dict:
        """
        Identify the signed-in Asset Management System user and what they are allowed to do.
        Use it for "who am I?", "what is my role?", "what can I do?" and "can I <action> <thing>?".
        Request only what the question needs - smaller answers cost fewer tokens:

        - include: which parts to return; any of
            "profile"      name, email, position, employee id, phone, company, organization,
                           reporting manager, and `id`: the user's own id
            "roles"        the role(s) assigned to the user: name, description, role_type,
                           is_system_role
            "permissions"  allowed actions grouped by entity type, e.g.
                           {"asset": ["add", "edit", "view"], "user": ["view"]}, plus is_owner
                           (an owner may do everything)
          Omit to get all three; pass [] to get none of them (only `scopes` and any `can` answers).
        - can: yes/no checks, each written "action:entity". Prefer this for a specific question
          ("can I delete assets?" -> can=["delete:asset"], include=[]). Returns
          {"delete:asset": true/false, ...}; at most 20 checks.
            action  add | edit | delete | view | manage
            entity  lower-case snake_case, e.g. asset, location, asset_category, user, role,
                    department, asset_transfer, asset_disposal, workflow, schedule
          A misspelt entity simply returns false, so copy names from "permissions" when unsure.

        Typical calls:
          whoami(include=["roles"])                       -> "What is my role?"
          whoami(include=["permissions"])                 -> "What can I do?"
          whoami(can=["edit:asset", "delete:asset"], include=[])
                                                          -> "Can I edit or delete assets?"
          whoami(include=["profile"])                     -> "Who am I logged in as?"

        `id` fields (user, roles) are opaque values. To filter by the signed-in user - "assets
        created by me", "assigned to me" - pass profile.id as the filter value (check the filter name
        in get_asset_search_schema). STRICT RULE: NEVER show ids to the user.

        Always includes `scopes`: the OAuth scopes granted to this connection (they decide which MCP
        tools you may call). Not covered: which locations, categories, statuses or departments the
        role may see - the asset tools already enforce that on every call. Read-only; never changes
        anything.
        """
        # None -> everything; [] -> nothing (just scopes + `can` answers).
        wanted = {"profile", "roles", "permissions"} if include is None else set(include)
        checks = _parse_checks(can)

        def _impl(identity):
            out: dict = {"scopes": identity.scopes}

            if wanted & {"profile", "roles"}:
                from apps.users.views import UserProfileView

                # The same view/serializer the web app's "me" call uses.
                me = call_view(UserProfileView.as_view({"get": "retrieve"}), identity, ME_PATH)
                if "profile" in wanted:
                    out["profile"] = {
                        **pick(me, _PROFILE_FIELDS),
                        "organization": identity.client_org.name,
                        "company": label(me.get("company_details")),
                        "reporting_manager": label(me.get("reporting_manager_detail")),
                    }
                if "roles" in wanted:
                    out["roles"] = [pick(r, _ROLE_FIELDS) for r in (me.get("roles") or [])]

            if "permissions" in wanted:
                out["permissions"] = _permissions(identity)
            if checks:
                company_id = identity.user.company_id
                out["can"] = {
                    f"{a}:{e}": bool(identity.user.has_permission(company_id, a, e)) for a, e in checks
                }
            return out

        return await run_as_user(_impl, tool="whoami", audit_args={"include": sorted(wanted), "can": can})


ME_PATH = "/api/v1/users/me/"
_PROFILE_FIELDS = ("id", "first_name", "last_name", "email", "position", "employee_id", "phone_number", "is_active")
_ROLE_FIELDS = ("id", "name", "description", "role_type", "is_system_role")
_CHECK_RE = re.compile(r"^([a-z_]{1,20}):([a-z_]{1,40})$")
MAX_CHECKS = 20


def _parse_checks(can: list[str] | None) -> list[tuple[str, str]]:
    """'delete:asset' -> ('delete', 'asset'). Strict format; anything else is a clear error to the AI."""
    if not can:
        return []
    if len(can) > MAX_CHECKS:
        raise ToolError(f"At most {MAX_CHECKS} permission checks per call.")
    parsed = []
    for item in can:
        m = _CHECK_RE.match(str(item).strip().lower())
        if not m:
            raise ToolError(f"'{item}' is not a valid check. Use 'action:entity', e.g. 'delete:asset'.")
        parsed.append((m.group(1), m.group(2)))
    return parsed


def _permissions(identity) -> dict:
    """
    Effective permissions from the SAME snapshot the REST permission classes consult
    (apps.core.context: owner flag + (action, entity_type) pairs across all of the user's roles).
    """
    from apps.core.context import get_permission_context, set_permission_context

    set_permission_context(identity.user)          # idempotent; run_as_user clears it afterwards
    ctx = get_permission_context()
    if ctx is None:                                  # should not happen; fail closed
        return {"is_owner": False, "by_entity": {}}
    by_entity: dict[str, list[str]] = {}
    for action, entity in sorted(ctx.permissions, key=lambda p: (p[1], p[0])):
        by_entity.setdefault(entity, []).append(action)
    result = {"is_owner": ctx.is_owner, "by_entity": by_entity}
    if ctx.is_owner:
        result["note"] = "Owner role: every action on every entity is allowed."
    return result
