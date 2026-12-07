# Django Migrations Guidelines - AMS

This document exists because of a real incident: a tenant migration crashed with
`Related model 'documents.documenttag' cannot be resolved` on a brand-new tenant,
five months after the migration that caused it was merged. Every existing tenant
had migrated fine. Read [Root cause](#root-cause-in-one-paragraph) once, then use
the [Pre-merge checklist](#pre-merge-checklist) every time you touch a migration.

---

## The core rule

**Django only guarantees the order you declare via `dependencies` (or `run_before`)
— never the order migrations were written, committed, or merged.**

If a migration in one app does `DeleteModel`, `RemoveField`, `RenameModel`, or
`RenameField` on something another app's migration still references via
`ForeignKey` / `OneToOneField` / `ManyToManyField`, the deleting migration **must**
declare an explicit dependency on whichever migration removes that reference first.
Otherwise, on an already-migrated environment it can look fine for months, and then
break the instant someone migrates a **fresh** database (new tenant) - because
Django is then free to schedule the deletion before the reference is ever created.

### Root cause, in one paragraph

`documents/migrations/0009` deleted `DocumentTag`/`DocumentType`. `assets/migrations/0002`
still had a live FK to both. The FK was only removed later, in `assets/migrations/0015`.
`documents/0009` depended on `documents/0008` only - nothing tied it to `assets/0015`.
On every real tenant, migrations happened to apply in safe chronological order, so
nobody noticed. Adding a brand-new app (`asset_tag_template`) changed which leaf
node Django's planner visited first, which flipped the computed order on a from-zero
migrate, and `documents/0009` ran before `assets/0002` for the first time ever. Fix:
one dependency line. The hard part was that nothing detected it for 5 months.

---

## When you MUST add a cross-app dependency

- Deleting a model that might be referenced from another app.
- Renaming a model or field that another app's migrations reference.
- Removing a field other apps' migrations still add/alter.

Before deleting or renaming a model, search **every app**, not just the ones you
think use it:

```bash
# case-insensitive: catches "app.model" in generated migrations AND any
# hand-written migration using different casing
grep -rEi "app_label\.model_name|ModelName" backend/apps/*/migrations/
```

Find the **last** migration (in any app) that still holds a live reference (i.e.
hasn't since had that field removed), and make your deleting migration depend on it.
Prefer adding the dependency to the migration doing the deleting - it's the one that
should declare what it needs, and it's self-documenting for the next person.

**Do not** try to fix ordering by renaming an app so it sorts differently
alphabetically. It can appear to work (Django's leaf-node traversal is alphabetical
by app label), but that's an internal implementation detail, not a contract - the
next app added, or a Django upgrade, can flip it back. It also drags in real risk
unrelated to this bug: renaming an app's label breaks `django_migrations` history,
`django_content_type` rows, and `auth_permission` on every already-provisioned
tenant. Always fix the actual dependency edge instead.

**Editing an already-applied migration's `dependencies` is safe.** It's the standard,
Django-documented way to fix ordering bugs found after the fact - it changes graph
metadata only, not what already ran. **Never edit an already-applied migration's
`operations`** - that changes what the file claims to have done versus what's
actually in the database.

---

## Field-level change rules

These are independent of the cross-app dependency rule above, but just as easy to
get wrong.

### Changing a field's type

**Never change an existing field's type in place** (e.g. editing a `CharField` to
an `IntegerField`, or a `ForeignKey` to point at a different model in the same
`AlterField`). Django's `AlterField` does a best-effort in-place column conversion,
which can silently truncate or corrupt data, or fail outright on tenants that
already have rows in that column, depending on the DB backend and the specific type
change involved. Instead it must go through two separate steps:

1. **Delete the old field** (`RemoveField`).
2. **Create the new field** (`AddField`) with the intended type - in a later
   migration, once any needed data backfill is handled.

Never collapse this into a single `AlterField` that swaps the type.

### Adding new fields to existing tables

**Every new field added to a model that already has migration history must be
nullable (`null=True`) or declare a `default`.** A brand-new tenant applies every
migration from zero, so this only bites on environments that already have rows in
the table - already-provisioned tenants, staging, prod - but those are exactly the
environments this whole document is about protecting. Django cannot add a
`NOT NULL` column with no default to a non-empty table. Pick a real default where
one makes sense, or use `null=True` (with a follow-up backfill/data migration if the
field must become required later) otherwise.

### Renaming fields

Renaming a field (`RenameField`) is permitted, but the rollout must not break the
codebase while it's in flight - other code (serializers, other apps, in-flight
branches) may still reference the old field name. When renaming:

- Define an alias for the old name (a model property or serializer-level alias,
  whichever is closer to where it's consumed) that forwards to the new field, and
  keep it until every caller has moved to the new name.
- Remove the alias only in a later, separate change, once you've confirmed nothing
  in the codebase (or any long-lived branch) still references the old name.

---

## Standard procedure to add or modify a migration

1. **Never run plain `python manage.py makemigrations`** - it's disabled in this
   project. Always use `ams_makemigrations`, and be deliberate about scope:
   ```bash
   docker-compose -f docker-compose.admin.yml run backend python manage.py ams_makemigrations <app_label>
   docker-compose -f docker-compose.admin.yml run backend python manage.py ams_makemigrations <app_label> --tenant "<uuid>"
   ```
2. **If adding a brand-new app**, decide `TENANT_SPECIFIC_APPS` vs
   `ADMIN_SPECIFIC_APPS` in `backend/settings/base.py` deliberately. Adding an app
   changes Django's internal migration-plan ordering for the *entire* graph (this is
   exactly what triggered the incident above) - it's not just "one more app in a
   list."
3. **Review the generated file before committing.** Are the `dependencies`
   sufficient? If it deletes, renames, or removes anything, run the cross-app
   search above.
4. **Run the graph check** (see below) - it must pass before you open an MR:
   ```bash
   docker-compose -f docker-compose.admin.yml run backend python manage.py ams_check_migration_graph
   ```
5. **Test against an actual fresh tenant**, not just your already-migrated local
   dev DB. An incrementally-updated dev database never replays history from zero,
   so it cannot catch this bug class - which is exactly how this one hid for 5
   months. Spin up a throwaway tenant (see `tenant-local-setup-readme.md`) or reset
   your local tenant schema and re-run `ams_migrate --tenant` from scratch.
6. **If the app is already live on real tenants**, run `ams_showmigrations` (or
   `TenantMigrationChecker` in `apps/multi_tenancy/services/migration.py`) across
   provisioned tenants before merging, to confirm your dependency assumption
   actually holds everywhere - not just "should hold given chronology."

---

## Automated test: `ams_check_migration_graph`

A new management command, `backend/apps/multi_tenancy/management/commands/ams_check_migration_graph.py`,
codifies the verification used to confirm the fix above. It replays the entire
tenant migration graph from zero, rendering the full model state after every
single migration - the same resolution step Django's `SchemaEditor` performs when
it needs an `AddField`'s target model. It answers exactly one question: **would
this graph succeed against a brand-new, empty tenant database?**

```bash
docker-compose -f docker-compose.admin.yml run backend python manage.py ams_check_migration_graph
```

- Exits `0` and prints `OK` if every migration resolves cleanly.
- Exits `1` with the exact failing step, the two model names involved, and what to
  fix, if not.

**What it does NOT do:** it doesn't touch a real database, run any SQL, or check
whether your migrations match your current `models.py` (that's
`ams_makemigrations --check --dry-run`, which is a separate, complementary check).
It only verifies internal graph consistency for a fresh replay.

**Recommended, not yet done:** today nothing runs in the `test` stage declared in
`.gitlab-ci.yml` - there is no CI job at all for the backend. Wiring
`ams_check_migration_graph` (plus `ams_makemigrations --check --dry-run`) into that
stage would have caught this exact bug at the commit that introduced
`asset_tag_template`, instead of at tenant-provisioning time.

---

## Remediation runbook: a tenant DB already hit `InconsistentMigrationHistory`

This happens when a tenant's database is left partially migrated by a crash (like
the original bug), and a later dependency fix makes Django notice the partial
history is now inconsistent. It's expected fallout, not a new bug - but it needs a
manual step, and the safe move differs by environment:

- **Local/dev tenant, no real data:** confirm via
  `docker exec -it postgres_ams_instance psql -U postgres -d <db> -c "SELECT app, name, applied FROM django_migrations WHERE app IN (...) ORDER BY id;"`
  exactly what's applied and what's missing. If the tenant never got far (as in the
  incident above - stuck one migration into `assets`), reset its schema and re-run
  provisioning from scratch:
  ```sql
  DROP SCHEMA public CASCADE;
  CREATE SCHEMA public;
  ```
  then re-run `ams_migrate --tenant <uuid>`.
- **Staging/prod:** never blindly drop a schema or `--fake` your way past this.
  Use `ams_showmigrations --tenant <uuid>` to see exactly what's applied, confirm
  whether the tenant actually has the schema changes the "missing" migrations would
  have made (it may already be fully consistent and just needs a targeted `--fake`
  for the specific gap), and escalate if unsure. Treat it case-by-case.

---

## Pre-merge checklist

- [ ] Used `ams_makemigrations`, not raw `makemigrations`
- [ ] Reviewed the generated migration's `dependencies` by hand
- [ ] If it deletes/renames/removes a field: grepped every app for cross-app
      references and added the missing dependency if needed
- [ ] `python manage.py ams_check_migration_graph` passes
- [ ] Tested against a **fresh** tenant database, not just an incrementally-updated
      local one
- [ ] No field type changed via a single `AlterField` - type changes go through
      delete-old-field then create-new-field
- [ ] Any new field is nullable or has a `default`
- [ ] Any renamed field keeps an alias for the old name until the rollout completes
- [ ] If the app already has live tenants: confirmed via `ams_showmigrations` that
      the dependency assumption holds across all of them
- [ ] No edits to the `operations` of an already-applied migration (dependency-only
      edits are fine)
