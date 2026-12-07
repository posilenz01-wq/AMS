from django.apps import AppConfig


class TableConfigConfig(AppConfig):
    """
    AppConfig for the table_config Django application.

    The ``ready()`` hook is the single place where all table configs are
    registered.  Each ``configs/<table>.py`` module calls
    ``registry.register()`` at module level, so a bare side-effect import
    here is all that is needed.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.table_config"
    verbose_name = "Table Configuration"

    def ready(self):
        """Register all table configurations at Django startup."""
        # Each import below is a side-effect: the module-level
        # ``registry.register()`` call inside the config file fires
        # immediately upon import.
        import apps.table_config.configs.asset           # noqa: F401
        import apps.table_config.configs.category        # noqa: F401
        import apps.table_config.configs.location        # noqa: F401
        import apps.table_config.configs.transfer        # noqa: F401
        import apps.table_config.configs.disposal        # noqa: F401
        import apps.table_config.configs.transfer_request  # noqa: F401  (request-level, metrics)
        import apps.table_config.configs.disposal_request  # noqa: F401  (request-level, metrics)
        import apps.table_config.configs.site            # noqa: F401
        import apps.table_config.configs.asset_status    # noqa: F401
        import apps.table_config.configs.asset_condition # noqa: F401
        import apps.table_config.configs.equipment_model # noqa: F401
        import apps.table_config.configs.activity_type        # noqa: F401
        import apps.table_config.configs.manufacturer         # noqa: F401
        import apps.table_config.configs.department           # noqa: F401
        import apps.table_config.configs.schedule             # noqa: F401
        import apps.table_config.configs.activity             # noqa: F401
        import apps.table_config.configs.user_group           # noqa: F401
        import apps.table_config.configs.cost_template        # noqa: F401
        import apps.table_config.configs.checklist_template   # noqa: F401
        import apps.table_config.configs.reports              # noqa: F401
        import apps.table_config.configs.audit_request        # noqa: F401
        import apps.table_config.configs.user                 # noqa: F401
        import apps.table_config.configs.role                 # noqa: F401
        import apps.table_config.configs.floor_plan              # noqa: F401
        import apps.table_config.configs.supplier              # noqa: F401
        import apps.table_config.configs.bulk_upload           # noqa: F401
        import apps.table_config.configs.workflow_template     # noqa: F401
        import apps.table_config.configs.workflow_transaction  # noqa: F401
        import apps.table_config.configs.approval_task         # noqa: F401
        import apps.table_config.configs.vehicle               # noqa: F401
        import apps.table_config.configs.asset_tag_template    # noqa: F401
        import apps.table_config.configs.rfid_reader           # noqa: F401
