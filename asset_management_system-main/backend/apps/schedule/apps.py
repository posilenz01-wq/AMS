from django.apps import AppConfig


class ScheduleConfig(AppConfig):
    name = 'apps.schedule'
    verbose_name = 'Schedule'

    def ready(self):
        import apps.schedule.signals  # noqa