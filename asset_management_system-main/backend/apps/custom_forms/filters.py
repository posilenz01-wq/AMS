import django_filters
from django.contrib.contenttypes.models import ContentType
from apps.custom_forms.models import CustomSection, SystemFieldVisibility, ListMaster, ListMasterOption


class ContentTypeFilter(django_filters.CharFilter):
    """
    Accepts either an integer ContentType PK or an 'app_label.model_name' string
    and filters by the resolved ContentType.
    Returns an empty queryset on invalid/unknown values.
    """

    def filter(self, qs, value):
        if not value:
            return qs
        
        try:

            if isinstance(value, str):
                value = value.strip()

                # Integer PK (e.g. ?content_type=5)
                if value.isdigit():
                    ct = ContentType.objects.get(pk=int(value))
                else:
                    # Dot-notation fallback (e.g. ?content_type=assets.asset)
                    app_label, model_name = value.split(".")
                    ct = ContentType.objects.get_by_natural_key(app_label, model_name)
                    
            elif isinstance(value, int):
                ct = ContentType.objects.get(pk=value)
            else:
                return qs.none()
            return qs.filter(content_type=ct)
        except (ValueError, ContentType.DoesNotExist):
            return qs.none()


class CustomSectionFilter(django_filters.FilterSet):
    """
    Filter CustomSection by content_type ('app_label.model_name').
    Example: ?content_type=assets.asset
    """
    content_type = ContentTypeFilter()

    class Meta:
        model = CustomSection
        fields = ["content_type"]


class SystemFieldVisibilityFilter(django_filters.FilterSet):
    """
    Filter SystemFieldVisibility by content_type and/or is_hidden.
    Example: ?content_type=assets.asset&is_hidden=false
    """
    content_type = ContentTypeFilter()

    class Meta:
        model = SystemFieldVisibility
        fields = ["content_type", "is_hidden"]


class ListMasterFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr="icontains")
    is_active = django_filters.BooleanFilter()

    class Meta:
        model = ListMaster
        fields = ["name", "is_active"]


class ListMasterOptionFilter(django_filters.FilterSet):
    list_master = django_filters.UUIDFilter()
    label = django_filters.CharFilter(lookup_expr="icontains")

    class Meta:
        model = ListMasterOption
        fields = ["list_master", "label"]
