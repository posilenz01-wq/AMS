"""
URL patterns for the roles and permissions API.
"""

from django.urls import path
from .role_views import (
    RoleView,
    PermissionView,
    RolePermissionView,
    RoleCategoryAccessView,
    RoleLocationAccessView,
    RoleStatusVisibilityView,
    RoleDepartmentAccessView,
    SystemRoleListView,
    RoleUserListView,
    UserRoleAssignmentView,
)
from apps.users.views import RoleDropdownListView
from .role_management_views import RoleManagementView

urlpatterns = [
    # Role management endpoints
    path('manage-roles/', RoleManagementView.as_view(), name='manage-role-create'),
    path('manage-roles/<uuid:role_id>/', RoleManagementView.as_view(), name='manage-role-detail'),
    
    # Roles endpoints Modular
    path('roles/', RoleView.as_view({'get': 'list', 'post': 'create'}), name='role-list'),
    path('roles/dropdown/', RoleDropdownListView.as_view(), name='roles-dropdown-list'),
    path('roles/<uuid:role_id>/', RoleView.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}), name='role-detail'),
    
    # Role user endpoints
    path('roles/<uuid:role_id>/users/', RoleUserListView.as_view({'get': 'list'}), name='role-user-list'),
    
    # System role endpoints
    path('system-roles/', SystemRoleListView.as_view({'get': 'list'}), name='system-role-list'),
    
    # # Permissions endpoints
    path('permissions/', PermissionView.as_view({'get':'list'}), name='permission-list'),
    #path('permissions/create/', PermissionView.as_view({'post':'create'}), name='permission-create'),
    path('permissions/<uuid:permission_id>/', PermissionView.as_view({'get':'retrieve'}), name='permission-detail'),
    
    #Role permissions endpoints
    path('roles/<uuid:role_id>/permissions/', RolePermissionView.as_view({'get': 'retrieve', 'post': 'create'}), name='role-permission-list'),
    path('roles/<uuid:role_id>/permissions/<uuid:permission_id>/', RolePermissionView.as_view({'get':'retrieve','delete': 'destroy'}), name='role-permission-delete'),
    
    # Role category access endpoints
    path('roles/<uuid:role_id>/categories/', RoleCategoryAccessView.as_view({'get': 'retrieve', 'post': 'create'}), name='role-category-list'),
    path('roles/<uuid:role_id>/categories/<uuid:category_id>/', RoleCategoryAccessView.as_view({'get':'retrieve','delete': 'destroy'}), name='role-category-delete'),
    
    # Role location access endpoints
    path('roles/<uuid:role_id>/locations/', RoleLocationAccessView.as_view({'get': 'retrieve', 'post': 'create'}), name='role-location-list'),
    path('roles/<uuid:role_id>/locations/<uuid:location_id>/', RoleLocationAccessView.as_view({'get':'retrieve','delete': 'destroy'}), name='role-location-delete'),
    
    # Role status visibility endpoints
    path('roles/<uuid:role_id>/statuses/', RoleStatusVisibilityView.as_view({'get': 'retrieve', 'post': 'create'}), name='role-status-list'),
    path('roles/<uuid:role_id>/statuses/<uuid:status_id>/', RoleStatusVisibilityView.as_view({'get': 'retrieve', 'delete': 'destroy'}), name='role-status-delete'),

    # Role department access endpoints
    path('roles/<uuid:role_id>/departments/', RoleDepartmentAccessView.as_view({'get': 'retrieve', 'post': 'create'}), name='role-department-list'),
    path('roles/<uuid:role_id>/departments/<uuid:department_id>/', RoleDepartmentAccessView.as_view({'get': 'retrieve', 'delete': 'destroy'}), name='role-department-delete'),

    # User role assignment endpoints
    path('users/<uuid:user_id>/roles/', UserRoleAssignmentView.as_view({'get':'list'}), name='user-role-assignment'),
]