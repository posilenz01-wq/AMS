"""
Audit Request table configuration.

Model: AuditRequest
Imported (side-effect) from TableConfigConfig.ready().

The same AuditRequest model is surfaced on three distinct UI screens that must
keep their named "Action Views" independent of one another:
  - audit_request    → Audit > Audit Request
  - pending_audit    → Audit > Pending Audit
  - reverifier_audit → Audit > Re-verifier Audit

Named views (UserTablePreference rows) are scoped purely by table_name, so each
screen is registered under its own slug to prevent a view created on one screen
from leaking onto the others. The column structure is identical across all three.

Column key format:
  - Root direct:  <field>
  - Root FK:      <field>_detail.<leaf>
  - Sub-model:    <related_name>_detail.<field>  (direct)
                  <related_name>_detail.<fk_field>_detail.<leaf>  (FK inside sub-model)

visible_by_default uses field_path:
  - "field_name"               for root fields
  - "related_name.field_name"  for sub-model fields
"""
from django.apps import apps

from apps.table_config.services.model_generator import ModelTableConfigGenerator

# Screens that share the AuditRequest model but need isolated named views.
# (slug, label) — one TableConfig is registered per entry.
_AUDIT_SCREENS = [
    ("audit_request", "Audit Requests"),
    ("pending_audit", "Pending Audits"),
    ("reverifier_audit", "Re-verifier Audits"),
]


def _register(name: str, label: str):
    AuditRequest = apps.get_model("audits", "AuditRequest")
    from apps.audits.models import AuditType, AuditScope, AuditStatus

    def _opts(choices):
        return [{"label": str(label), "value": value} for value, label in choices]

    ModelTableConfigGenerator.generate_and_register(
        model_class=AuditRequest,
        name=name,
        label=label,

        # -----------------------------------------------------------------------
        # Fields to skip on the root model (additive to global defaults:
        # id, company, is_deleted, created_by, updated_by, custom_fields, history)
        # -----------------------------------------------------------------------
        exclude_fields={
            "assigned_auditor",
            "re_verifier",
            "created_by",
        },

        # -----------------------------------------------------------------------
        # Filter configurations for runtime filtering.
        # Choice fields need a full config (options + operators) because the
        # override replaces the auto-generated config entirely.
        # -----------------------------------------------------------------------
        filter_config_overrides={
            "name": {"operators": ["icontains"]},
            "audit_type": {
                "operators": ["exact"],
                "multiple": False,
                "options": _opts(AuditType.choices),
                "label_key": "label",
                "value_key": "value",
            },
            "audit_scope": {
                "operators": ["exact"],
                "multiple": False,
                "options": _opts(AuditScope.choices),
                "label_key": "label",
                "value_key": "value",
            },
            "status": {
                "operators": ["exact"],
                "multiple": False,
                "options": _opts(AuditStatus.choices),
                "label_key": "label",
                "value_key": "value",
            },
            "start_date": {"operators": ["gte", "lte", "exact"]},
            "end_date": {"operators": ["gte", "lte", "exact"]},
            "created_at": {"operators": ["gte", "lte", "exact"]},
            "updated_at": {"operators": ["gte", "lte", "exact"]},
        },

        # -----------------------------------------------------------------------
        # Sub-models — one level deep.
        # include_fields is a whitelist; when set it bypasses _GLOBAL_EXCLUDE.
        # -----------------------------------------------------------------------
        sub_models={
            "assigned_auditor": {
                "relation": "o2o",
                "include_fields": {
                    "name",
                },
            },
            "re_verifier": {
                "relation": "o2o",
                "include_fields": {
                    "name",
                },
            },
            "created_by": {
                "relation": "o2o",
                "include_fields": {
                    "name",
                },
            },
        },

        # -----------------------------------------------------------------------
        # cell_type overrides — keyed by field_path.
        # -----------------------------------------------------------------------
        cell_type_overrides={
            "status": "badge",
            "audit_type": "badge",
            "start_date": "date",
            "end_date": "date",
            "created_at": "date",
            "updated_at": "date",
        },

        # -----------------------------------------------------------------------
        # Columns visible on the initial table load (all others hidden by default).
        # Matches the original AuditRequestList component column set exactly:
        #   Name → Type → Start Date → End Date → Status → Created By → Created At
        # -----------------------------------------------------------------------
        visible_by_default={
            "name",
            "audit_type",
            "start_date",
            "end_date",
            "status",
            "created_by.name",
            "created_at",
        },

        # -----------------------------------------------------------------------
        # Post-generation column patches — keyed by the generated column key.
        # `order` controls the column position (ascending = left to right).
        # -----------------------------------------------------------------------
        column_patches={
            # ── Main audit details — leftmost ────────────────────────────
            "name":                                     {"label": "Name",        "order": 10, "width": 200},
            "audit_type":                               {"label": "Type",        "order": 20, "width": 120},
            "start_date":                               {"label": "Start Date",  "order": 30, "width": 120},
            "end_date":                                 {"label": "End Date",    "order": 40, "width": 120},
            "status":                                   {"label": "Status",      "order": 50, "width": 150},
            
            # ── User details ─────────────────────────────────────────────
            "created_by_detail":                   {"label": "Created By",         "order": 60, "width": 150},
           
            
            # ── Timestamps ───────────────────────────────────────────────
            "created_at":                               {"label": "Created At",  "order": 70, "width": 140},
            "updated_at":                               {"label": "Updated At",  "order": 80, "width": 140, "visible": False},

            # ── Hidden by default — available via ⚙ gear icon ────────────────
            "audit_scope":                              {"label": "Audit Scope",        "order": 90, "width": 120, "visible": False},
            "assigned_auditor_detail":             {"label": "Assigned Auditor",   "order": 100, "width": 150, "visible": False},
            "re_verifier_detail":                  {"label": "Re-verifier",        "order": 110, "width": 150, "visible": False}
        },

        extra_cf_injections=[],
    )


def _build():
    for name, label in _AUDIT_SCREENS:
        _register(name, label)


_build()