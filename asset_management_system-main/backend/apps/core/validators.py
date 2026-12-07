"""
Reusable serializer-level validators for user-assignment fields.
"""

import uuid

from rest_framework import serializers


def validate_assignable_users(user_ids, *, require_active=True, require_app_access=False, label="users"):
    """
    Validate that every given user id is eligible to be assigned.

    Use wherever a serializer assigns one or more users to a role that
    requires an actual AMS login (e.g. workflow approver, audit auditor/
    re-verifier, schedule user-group member). Do NOT use this for fields
    that must accept any user regardless of access status (e.g. asset
    "Assigned To", asset transfer "Target User").

    Args:
        user_ids: A single user id, or an iterable of user ids (UUID/str/int).
        require_active: If True, reject any id belonging to an inactive user.
        require_app_access: If True, reject any id belonging to a user with
            `has_app_access=False`.
        label: Noun used in the error message (e.g. "users", "approver").

    Returns:
        The original `user_ids`, unchanged, for use inline in a `validate_*`
        method.

    Raises:
        serializers.ValidationError: if any id fails a requested check.
    """
    from django.contrib.auth import get_user_model

    User = get_user_model()

    if isinstance(user_ids, (str, int, uuid.UUID)):
        ids = [user_ids]
    else:
        ids = list(user_ids)

    if not ids:
        return user_ids

    queryset = User.objects.filter(id__in=ids)

    if require_active:
        inactive = queryset.filter(is_active=False).exists()
        if inactive:
            raise serializers.ValidationError(f"Only active {label} can be assigned.")

    if require_app_access:
        no_access = queryset.filter(has_app_access=False).exists()
        if no_access:
            raise serializers.ValidationError(
                f"Only {label} with application access enabled can be assigned."
            )

    return user_ids


def validate_user_has_app_access(users, *, label="users"):
    """
    Validate that the given user(s) are active and have application access
    enabled.

    Unlike `validate_assignable_users`, this takes already-resolved User
    instance(s) — e.g. a serializer field value coming from a
    PrimaryKeyRelatedField, where the instance is already loaded — and
    checks `is_active`/`has_app_access` directly on the instance(s) with no
    additional database query. Prefer this over `validate_assignable_users`
    whenever the caller already has the instance(s) in hand.

    Args:
        users: A single User instance, or an iterable of User instances.
            Falsy (None, empty) is a no-op.
        label: Noun used in the error message (e.g. "users", "approvers").

    Returns:
        The original `users`, unchanged, for use inline in a `validate_*`
        method.

    Raises:
        serializers.ValidationError: if any given user is inactive or has
            `has_app_access=False`.
    """
    if not users:
        return users

    from django.contrib.auth import get_user_model

    User = get_user_model()

    instances = [users] if isinstance(users, User) else list(users)

    if any(not getattr(instance, 'is_active', True) for instance in instances):
        raise serializers.ValidationError(f"Only active {label} can be assigned.")

    if any(not getattr(instance, 'has_app_access', True) for instance in instances):
        raise serializers.ValidationError(
            f"Only {label} with application access enabled can be assigned."
        )

    return users
