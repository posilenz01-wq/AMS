"""
Table Configuration Registry.

TableConfig and ColumnConfig are Python dataclasses that describe the static
structure of a table (columns, filter types, sort keys).  They live in Python
code, not the database — only the user's overrides (visible/order/width) are
persisted via UserTablePreference.

Usage
-----
from apps.table_config.registry import ColumnConfig, TableConfig, registry

registry.register(TableConfig(
    name="asset",
    label="Asset Listing",
    content_type_label="assets.asset",
    columns=[
        ColumnConfig(key="asset_name", label="Asset Name", order=0),
        ...
    ],
))
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ColumnConfig:
    """
    Describes a single column in a listing table.

    Fields
    ------
    key          : Dotted path used by the frontend to read the row value.
                   e.g. "asset_name" or "location.name"
    label        : Human-readable column header.
    order        : Default display position (0-based, ascending).
    cell_type    : Frontend rendering hint — textbox | number | date | boolean | badge | link
    sort_key     : Query parameter sent to the list API for ORDER BY.
                   Empty string means the column is not sortable.
    filter_key   : Query parameter sent to the list API for filtering.
                   Empty string means the column is not filterable.
    filter_type  : text | number | date | select | tree | boolean
    filter_config: Extra filter metadata (options list, operators, async datasource, etc.)
    visible      : Default visibility. Overridden per user via UserTablePreference.
    width        : Default column width in pixels. Overridden per user.
    relation_type: Relationship of this column's data to the root model.
                   "direct"     — plain field on the root model.
                   "fk"         — FK on root model; runtime filter uses <filter_key>__id with IN.
                   "o2o"        — field on a OneToOne related model; full ORM path in filter_key.
                   "o2m"        — reverse FK / O2M field; runtime filter auto-applies .distinct().
                                  sort_key must be "" (sorting on O2M produces duplicate rows).
                   "annotation" — queryset annotation; the view must call .annotate() first.
    """

    key: str
    label: str
    order: int
    cell_type: str = "textbox"
    sort_key: str = ""
    filter_key: str = ""
    filter_type: str = "text"
    filter_config: Optional[dict] = None
    visible: bool = True
    width: int = 180
    relation_type: str = "direct"


@dataclass
class TableConfig:
    """
    Describes the static structure of a listing table.

    Fields
    ------
    name               : Slug identifier used in API URLs and UserTablePreference.
    label              : Human-readable table title.
    content_type_label : "app_label.model_name" string used to resolve Django ContentType id.
    columns            : Ordered list of ColumnConfig instances.
    pagination         : Whether the table is paginated.
    page_size          : Default page size.
    enable_multi_filter: Frontend flag enabling AND/OR compound filter construction.
                         Satisfies the Search Customization requirement.
    """

    name: str
    label: str
    content_type_label: str
    columns: list[ColumnConfig] = field(default_factory=list)
    pagination: bool = True
    page_size: int = 20
    enable_multi_filter: bool = True
    extra_cf_injections: list[dict] = field(default_factory=list)


class TableConfigRegistry:
    """
    Module-level singleton that holds all registered TableConfig instances.

    Configs are registered at Django startup from each app's
    ``AppConfig.ready()`` by importing the relevant ``configs/<table>.py`` module.
    The registry itself is read-only at request time.
    """

    def __init__(self):
        """Initialise an empty registry dict keyed by TableConfig.name."""
        self._registry: dict[str, TableConfig] = {}

    def register(self, config: TableConfig) -> None:
        """Register a TableConfig.  Calling this twice with the same name overwrites."""
        self._registry[config.name] = config

    def get(self, name: str) -> Optional[TableConfig]:
        """Return the TableConfig for *name*, or None if not registered."""
        return self._registry.get(name)

    def all(self) -> dict[str, TableConfig]:
        """Return a snapshot of all registered configs."""
        return dict(self._registry)


# Module-level singleton — import this wherever you need to register or look up configs.
registry = TableConfigRegistry()
