"""
AppConfig for the workflows app.
"""

from django.apps import AppConfig


class WorkflowsConfig(AppConfig):
    """
    Configuration for the workflows app.
    """
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.workflows'
    verbose_name = 'Workflow Management'
    
    def ready(self):
        """
        Connect signals when the app is ready.
        Import entity handler modules so their WorkflowEntityHandler subclasses
        self-register with WorkflowHandlerRegistry via __init_subclass__.
        """
        import apps.workflows.signals  # noqa: F401 – registers signal handlers

        # Entity workflow handlers — must be imported here so the metaclass
        # registers each handler with WorkflowHandlerRegistry before any
        # request is processed.
        import apps.assets.transfers.workflow_handlers  # noqa: F401
        import apps.assets.disposals.workflow_handlers  # noqa: F401
        import apps.assets.workflow_handlers             # noqa: F401
        import apps.master.workflow_handlers             # noqa: F401
        import apps.users.workflow_handlers              # noqa: F401
