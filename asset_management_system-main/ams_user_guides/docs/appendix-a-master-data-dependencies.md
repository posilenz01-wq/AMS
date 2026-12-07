# Appendix A — Master Data Dependencies

**Reference Document** &nbsp;|&nbsp; **Audience:** Admin, Owner

---

## Overview

This appendix shows how master data entities depend on each other. **Set up entities from top to bottom** — an entity cannot be created until its dependencies exist.

---

## Dependency Tree

```
Countries                               ← pre-loaded reference data (no screen)
  └── States                            ← pre-loaded; depends on Country (no screen)
       └── Sites                        ← depends on Country and State (State is required on screen)
            └── Locations               ← depends on Site; parent Location
                                          (hierarchical: Building → Block → Floor → Zone → Room → Sub Location;
                                           the first location of a Site must be a Building)

Departments                             ← standalone

Asset Categories                        ← standalone; self-referencing hierarchy (parent category)

Asset Statuses                          ← standalone

Asset Conditions                        ← standalone

Manufacturers                           ← standalone
  └── Models                            ← depends on Manufacturer

Suppliers                               ← standalone (name + description)

Activity Types                          ← standalone

User Groups                             ← depends on Users (for members)

Checklist Templates                     ← standalone

Cost Templates                          ← standalone

Roles                                   ← standalone
  └── Permissions                       ← system-defined; assigned to Roles

Users                                   ← depends on: Departments, Locations, Roles, Users (Reporting Manager)

─────────────────────────────────────────────────────────────
OPERATIONAL ENTITIES (depend on master data above)
─────────────────────────────────────────────────────────────

Assets                                  ← depends on: Categories, Statuses, Conditions,
                                           Locations, Departments, Manufacturers, Models,
                                           Suppliers, Users

Floor Plans                             ← depends on: Locations
  └── Floor plan areas (sub-locations)  ← depend on: the plan's Location and its child Locations

RFID Readers                            ← depends on: Locations
                                           (Reader Type is a fixed dropdown — Entry, Exit,
                                            Warehouse, Handheld, Other — not master data)

Vehicles                                ← depends on: Manufacturers, Models

Workflow Templates                      ← depends on: Roles, Users (for approval levels)

Schedules                               ← depends on: Activity Types, Assets, Locations,
                                           User Groups, Cost Templates, Checklist Templates

Audit Requests                          ← depends on: Categories, Statuses, Conditions,
                                           Locations, Departments, Users

Transfer Requests                       ← depends on: Assets, Locations, Departments, Users, Vehicles

Disposal Requests                       ← depends on: Assets
```

---

## Recommended Setup Sequence

| Order | Entity | Prerequisites |
|---|---|---|
| 1 | Countries | *(pre-loaded — no screen)* |
| 2 | States | *(pre-loaded — no screen)* |
| 3 | Sites | Countries, States |
| 4 | Locations | Sites |
| 5 | Departments | *(none)* |
| 6 | Asset Categories | *(none — self-referencing)* |
| 7 | Asset Statuses | *(none)* |
| 8 | Asset Conditions | *(none)* |
| 9 | Manufacturers | *(none)* |
| 10 | Models | Manufacturers |
| 11 | Suppliers | *(none)* |
| 12 | Activity Types | *(none)* |
| 13 | Checklist Templates | *(none)* |
| 14 | Cost Templates | *(none)* |
| 15 | Roles | *(none)* |
| 16 | Users | Departments, Locations, Roles |
| 17 | User Groups | Users |
| 18 | Assets | Steps 4–11, 16 |
| 19 | Workflow Templates | Roles, Users |
| 20 | Everything else | As needed |

---

## Key Dependency Rules

| Rule | Detail |
|---|---|
| **State → Country** | A State must belong to a Country |
| **Site → Country** | A Site must have a Country; the State (required on screen) must belong to the same Country |
| **Location → Site** | Every Location must belong to a Site; the first Location in a Site must be a Building |
| **Location → Parent** | A Location's parent must be a **higher** level in the same Site: Block → Building; Floor → Building or Block; Zone → Building, Block or Floor; Room → Building, Block, Floor or Zone; Sub Location → any of those or Room. Levels may be skipped; Buildings have no parent |
| **Category → Parent Category** | Optional; a category cannot be its own parent or sit under its own descendants |
| **Category → Depreciation defaults** | Rate, useful life and residual % are required on every category and flow into new assets |
| **Model → Manufacturer** | A Model must belong to a Manufacturer; it cannot be moved to another Manufacturer later |
| **Floor Plan → Location** | A floor plan must be linked to a Location; its areas can only use that Location and its descendants, one area per Location |
| **Asset → Category** | Every asset must have a Category |
| **Asset → Status** | Every asset must have a Status |
| **Asset → Location** | Every asset must have a Location |
| **User → Department** | Every user must be assigned a Department |
| **User → Location** | Every user must be assigned at least one Location |
| **User → Role** | Every user must have a Role |
| **User → Reporting Manager** | Every user must have a Reporting Manager (another User) |

---

## Delete Restrictions (what blocks removing a master)

Masters are **soft-deleted** (hidden, name reusable). Deletion is refused while other records depend on them:

| Master | Blocked while… | Otherwise |
|---|---|---|
| **Site** | it still has Locations | — |
| **Location** | it has child locations, assets, supplier-location links, transfer requests/history, schedules, activities, user-group members, workflow conditions, open audits or audit configurations | — |
| **Department** | assets are assigned to it, or it is used in workflow conditions/transactions or audit assets | — |
| **Asset Category** | it has child categories or assets, is linked to a supplier, used in workflow conditions, audit assets or audit configurations | — |
| **Asset Status / Asset Condition** | assets use it, or it is used in workflow conditions, audit assets or audit configurations | — |
| **Manufacturer** | *(never blocked)* | Its Models are deleted too; assets keep existing but lose manufacturer/model values |
| **Model** | *(never blocked)* | Assets lose the model value |
| **Supplier** | *(never blocked)* | Cleared from asset purchase/warranty/AMC vendor fields |

---

**Back to:** [Index](index.md) · [Master Data Configuration](02-master-data-configuration.md)
