import logging
import sys

from django.apps import AppConfig

logger = logging.getLogger(__name__)

# Management commands that don't serve requests and don't need vault / auth connectivity.
SKIP_INIT_COMMANDS = frozenset({
    "collectstatic",
    "shell",
    "shell_plus",
    "check",
    "showmigrations",
    "compilemessages",
    "help",
    "version",
    "diffsettings",
})


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    verbose_name = "Core Infrastructure"

    def ready(self) -> None:
        command = sys.argv[1] if len(sys.argv) > 1 else ""
        if command in SKIP_INIT_COMMANDS:
            logger.info(
                "CoreConfig.ready(): skipping infrastructure init for management command '%s'",
                command,
            )
            return

        from apps.core.infrastructure.registry import initialize
        initialize()
