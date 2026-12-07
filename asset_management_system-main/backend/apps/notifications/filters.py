import django_filters
from apps.notifications.models import Notification, NotificationType


class NotificationFilter(django_filters.FilterSet):
    """
    Filter for notifications.
    """
    notification_type = django_filters.ChoiceFilter(choices=NotificationType.choices)
    
    class Meta:
        model = Notification
        fields = ['notification_type']