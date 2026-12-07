"""
Permission context management for the Asset Management System.

Mirrors company_context.py — stores the current user's flattened permission
set in thread-local storage so that every HasEntityPermission check within a
request is an O(1) frozenset lookup instead of iterating role → RolePermission
→ Permission each time.

Lifecycle
---------
Request arrives
  └─ DRF evaluates request.user (prefetch cache loaded by detailed_qs=True)
  └─ First call to User.has_permission()
       └─ set_permission_context(user)   ← lazy init, builds once from cache
       └─ subsequent checks → O(1) frozenset lookup
Request ends
  └─ Auth0Middleware / TokenValidationMiddleware   → clear_permission_context()

Non-request contexts (Celery tasks, management commands, tests)
  └─ use the permission_context(user) context manager
"""

import threading
from contextlib import contextmanager
from dataclasses import dataclass, field

_permission_context = threading.local()


@dataclass(frozen=True)
class UserPermissionContext:
    """
    Immutable snapshot of a user's permissions for one request.

    Attributes:
        user_id     : str — UUID of the user (as string)
        is_owner    : bool — True when the user holds any 'owner' system role;
                             bypasses all entity-level checks
        permissions : frozenset[tuple[str, str]] — flat set of
                      (action, entity_type) pairs, e.g.
                      {("view", "asset"), ("edit", "asset"), ("add", "user"), ...}
    """
    user_id: str
    is_owner: bool
    permissions: frozenset = field(default_factory=frozenset)


def build_permission_set(user) -> UserPermissionContext:
    """
    Build a UserPermissionContext snapshot using exactly 2 DB queries.

    Replaces the nested reverse-accessor loop with direct ORM filters so
    there is no dependency on the prefetch cache state and no N+1 risk.

    Query 1 — EXISTS on UserRoleAssignment joining Role:
        Checks whether the user holds any 'owner' system role.  Short-circuits
        early so Query 2 is skipped for owners.

    Query 2 — filter on RolePermission joining Role → UserRoleAssignment:
        Retrieves every (action, entity_type) pair across ALL of the user's
        roles in a single SQL JOIN, returning only the two columns needed.
    """
    from apps.users.models import UserRoleAssignment, RolePermission

    # Query 1: one EXISTS — is this user an owner?
    is_owner = UserRoleAssignment.objects.filter(
        user=user,
        role__is_system_role=True,
        role__role_type='owner',
    ).exists()

    if is_owner:
        return UserPermissionContext(
            user_id=str(user.pk),
            is_owner=True,
            permissions=frozenset(),
        )

    # Query 2: one JOIN — all (action, entity_type) pairs across every role
    permission_pairs = RolePermission.objects.filter(
        role__user_assignments__user=user,
    ).values_list('permission__action', 'permission__entity_type')

    return UserPermissionContext(
        user_id=str(user.pk),
        is_owner=False,
        permissions=frozenset(permission_pairs),
    )


def set_permission_context(user) -> None:
    """
    Build and store the UserPermissionContext snapshot in thread-local storage.

    Idempotent: if the context is already set for the same user, this is a
    no-op, so it is safe to call from User.has_permission() on every request.

    Args:
        user: A User model instance whose prefetch cache is already loaded.
    """
    existing: UserPermissionContext | None = getattr(_permission_context, "user_permissions", None)
    if existing is not None and existing.user_id == str(user.pk):
        return                                              # already set for this user
    _permission_context.user_permissions = build_permission_set(user)


def get_permission_context() -> UserPermissionContext | None:
    """
    Return the current UserPermissionContext from thread-local storage,
    or None if the context has not been set yet.
    """
    return getattr(_permission_context, "user_permissions", None)


def clear_permission_context() -> None:
    """
    Remove the permission context from thread-local storage.

    Must be called at the end of every request (in middleware finally/teardown
    blocks) to prevent the context from leaking across requests in a
    thread-pool worker.
    """
    if hasattr(_permission_context, "user_permissions"):
        delattr(_permission_context, "user_permissions")


def has_permission(action: str, entity_type: str) -> bool | None:
    """
    Check if the current user has a specific permission using the cached context.

    Return values are a three-valued logic:
        True  — user has the permission (answered from cache)
        False — user does not have the permission (answered from cache)
        None  — context not yet set; caller must fall back to the DB path

    Args:
        action      : e.g. "view", "add", "edit", "delete"
        entity_type : e.g. "asset", "user", "role"
    """
    ctx = get_permission_context()
    if ctx is None:
        return None
    if ctx.is_owner:
        return True
    return (action, entity_type) in ctx.permissions

