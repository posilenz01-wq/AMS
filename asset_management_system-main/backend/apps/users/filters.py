import django_filters
from django.db.models import Q, Value, CharField
from django.db.models.functions import Concat
from apps.users.models import User, Role

class UserFilter(django_filters.FilterSet):

    reporting_manager = django_filters.UUIDFilter(field_name="reporting_manager__id")
    position = django_filters.CharFilter(lookup_expr="icontains")
    email = django_filters.CharFilter(lookup_expr="icontains")
    employee_id = django_filters.CharFilter(lookup_expr="icontains")
    is_active = django_filters.BooleanFilter()
    phone_number = django_filters.CharFilter(lookup_expr="icontains")
    auth0_user_id = django_filters.CharFilter(lookup_expr="icontains")
    invitation_sent_at = django_filters.DateFromToRangeFilter()
    invitation_accepted_at = django_filters.DateFromToRangeFilter()
    role = django_filters.UUIDFilter(field_name="role_assignments__role__id")

    # filter by name includes first name, last name and email
    name = django_filters.CharFilter(field_name="name", method="filter_name")

    # extended filter
    reporting_managers = django_filters.BaseInFilter(field_name="reporting_manager__id", lookup_expr="in")

    roles = django_filters.BaseInFilter(field_name="role_assignments__role__id", lookup_expr="in")

    def filter_name(self, queryset, name, value):
        return queryset.filter(
            Q(first_name__icontains=value) |
            Q(last_name__icontains=value) |
            Q(email__icontains=value)
        )

    class Meta:
        model = User
        fields = [
            "name",
            "position",
            "email",
            "employee_id",
            "is_active",
            "reporting_manager",
            "phone_number",
            "auth0_user_id",
            "invitation_sent_at",
            "invitation_accepted_at",
            "role",
            "reporting_managers",
            "roles",
            ]


class UserDropdownFilter(UserFilter):
    """
    UserFilter variant for endpoints that only display a user's name (see
    UserWebDropdownSerializer.get_name / UserMobileDropdownSerializer.get_name:
    "{first_name} {last_name}", falling back to username when either is blank).

    Adds "search" scoped to that displayed name, rather than the plain
    OR-across-fields DRF SearchFilter used on the main user list (which also
    matches on email/username and would be wrong here — this dropdown never
    shows those, so matching on them would surface unrelated users, e.g.
    searching "te" matching a user's *username* even though their displayed
    name ("NR Admin") has nothing to do with "te").
    """

    search = django_filters.CharFilter(method="filter_search")

    def filter_search(self, queryset, name, value):
        value = value.strip()
        if not value:
            return queryset

        has_full_name = (
            Q(first_name__isnull=False) & Q(last_name__isnull=False)
            & ~Q(first_name='') & ~Q(last_name='')
        )
        queryset = queryset.annotate(
            full_name=Concat('first_name', Value(' '), 'last_name', output_field=CharField())
        )

        name_match = Q()
        for term in value.split():
            name_match &= Q(full_name__icontains=term)

        return queryset.filter(
            (has_full_name & name_match) | (~has_full_name & Q(username__icontains=value))
        )

    class Meta(UserFilter.Meta):
        fields = UserFilter.Meta.fields + ["search"]


class RoleFilter(django_filters.FilterSet):
    
    name = django_filters.CharFilter(lookup_expr="icontains")
    description = django_filters.CharFilter(lookup_expr="icontains")
    is_system_role = django_filters.BooleanFilter()
    permission_action = django_filters.CharFilter(field_name="permissions__permission__action") #exact match
    permission_entity_type = django_filters.CharFilter(field_name="permissions__permission__entity_type")

    class Meta:
        model = Role
        fields = [
            "name", 
            "description", 
            "is_system_role", 
            "permission_action", 
            "permission_entity_type"
            ]
        
    @property
    def qs(self):
        # override queryset to remove duplicates
        return super().qs.distinct()