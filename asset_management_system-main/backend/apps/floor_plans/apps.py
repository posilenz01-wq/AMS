"""
Floor Plans app configuration.
"""

from django.apps import AppConfig


class FloorPlansConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.floor_plans'
    verbose_name = 'Floor Plans'