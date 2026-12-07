"""
Replays the full tenant migration graph from zero, rendering the resulting
Django model state after every single migration - the same resolution step
Django's SchemaEditor performs when it needs to know an AddField's target
model (e.g. the column type for a ForeignKey). This answers one question:
"would this graph succeed against a brand-new, empty tenant database?"

Regular `manage.py check` / `ams_makemigrations --check` only validate the
FINAL state - whether the on-disk migrations match the current models. They
do NOT catch a migration in one app deleting a model that another app's
migration still holds a live FK/M2M to, when nothing in the dependency graph
forces the correct order. That class of bug only surfaces the first time
someone migrates a tenant database from absolute zero, which is exactly why
it is easy to merge and forget: every already-migrated tenant applied the
same migrations in real chronological (safe) order and never notices.

Run this after adding or editing any migration that does DeleteModel,
RemoveField, RenameModel, or RenameField on a model that might still be
referenced from another app's migration history.
"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.migrations.loader import MigrationLoader
from django.db.migrations.state import ProjectState


class Command(BaseCommand):
    help = "Verify the tenant migration graph replays cleanly against a brand-new database."

    # This only inspects migration files/state; it doesn't need URL/app
    # system checks (which would otherwise fail on unrelated missing deps).
    requires_system_checks = []

    def handle(self, *args, **options):
        admin_apps = getattr(settings, "ADMIN_SPECIFIC_APPS", [])
        settings.MIGRATION_MODULES = {app.split(".")[-1]: None for app in admin_apps}

        loader = MigrationLoader(None, ignore_no_migrations=True)

        try:
            loader.graph.ensure_not_cyclic()
        except Exception as exc:
            raise CommandError(f"Migration graph has a dependency cycle: {exc}")

        graph = loader.graph
        applied, plan = set(), []
        for target in sorted(graph.leaf_nodes()):
            for node in graph.forwards_plan(target):
                if node not in applied:
                    plan.append(node)
                    applied.add(node)

        self.stdout.write(
            f"Replaying {len(plan)} migrations against a simulated fresh tenant database..."
        )

        state = ProjectState(real_apps=loader.unmigrated_apps)
        for i, key in enumerate(plan, start=1):
            state = graph.nodes[key].mutate_state(state, preserve=True)
            try:
                state.clone().apps
            except ValueError as exc:
                raise CommandError(
                    f"\nFAILED at step {i}/{len(plan)}: {key[0]}.{key[1]}\n"
                    f"{exc}\n\n"
                    "An earlier migration in this plan deleted/renamed a model that this "
                    "migration still references, with no dependency forcing the correct "
                    "order. A brand-new tenant will fail to migrate.\n"
                    "Fix: add the migration that removes/alters the reference as an "
                    "explicit dependency of the migration that deletes the model."
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"OK - all {len(plan)} migrations resolve cleanly against a fresh database."
            )
        )
