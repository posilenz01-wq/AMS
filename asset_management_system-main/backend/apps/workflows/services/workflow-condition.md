# ─── Sample Data Structures ───────────────────────────────────────────────────

simple = {
    "name": "Alice",
    "age": 30,
    "status": None          # field EXISTS but value is None
}

nested = {
    "user": {
        "name": "Bob",
        "address": {
            "city": "London",
            "zip": "E1 6RF"
        }
    }
}

deep = {
    "level1": {
        "level2": {
            "level3": {
                "level4": {
                    "secret": "found me"
                }
            }
        }
    }
}

with_list = {
    "orders": [
        {"id": 1, "status": "active",  "amount": 100},
        {"id": 2, "status": "pending", "amount": 200},
        {"id": 3, "status": "closed",  "amount": 300},
    ]
}

duplicate_keys = {
    "user": {
        "status": "active"       # "status" at level 2
    },
    "subscription": {
        "status": "expired"      # "status" also at level 2 (sibling)
    }
}

null_value_data = {
    "outer": {
        "inner": {
            "target": None       # EXISTS but None — the tricky case
        }
    }
}

circular = {}
circular["self"] = circular     # circular reference


# ─── 1. Simple field found ─────────────────────────────────────────────────────

_search_nested_value(simple, "name")
# → "Alice"

_search_nested_value(simple, "age")
# → 30


# ─── 2. Field exists but value is None  (old code returned None = ambiguous) ──

_search_nested_value(simple, "status")
# → None              ✅ field EXISTS, value is None

_search_nested_value(simple, "missing_field")
# → _SENTINEL         ✅ field does NOT exist


# ─── 3. Nested dot-notation path ──────────────────────────────────────────────

_search_nested_value(nested, "user.address.city")
# → "London"

_search_nested_value(nested, "user.address.zip")
# → "E1 6RF"

_search_nested_value(nested, "user.address.country")
# → _SENTINEL         field doesn't exist at that path


# ─── 4. Deep nesting (simple field name, no path) ─────────────────────────────

_search_nested_value(deep, "secret")
# → "found me"        crawls all the way down to level4

_search_nested_value(deep, "ghost")
# → _SENTINEL         not found anywhere


# ─── 5. Null value deep in nesting  (old code would silently stop here) ────────

_search_nested_value(null_value_data, "target")
# → None              ✅ correctly returns None (field exists)

_search_nested_value(null_value_data, "target") is _SENTINEL
# → False             ✅ confirms field was FOUND (value just happens to be None)

_search_nested_value(null_value_data, "ghost") is _SENTINEL
# → True              ✅ confirms field is MISSING


# ─── 6. Wildcard list expansion ───────────────────────────────────────────────

_search_nested_value(with_list, "orders[*].status")
# → "active"          single mode: returns first match only

_search_nested_value(with_list, "orders[*].status", return_all=True)
# → ["active", "pending", "closed"]    all matches across the list

_search_nested_value(with_list, "orders[*].amount", return_all=True)
# → [100, 200, 300]

_search_nested_value(with_list, "orders[*].missing_key", return_all=True)
# → []                no matches, empty list


# ─── 7. Duplicate keys across siblings (return_all) ───────────────────────────

_search_nested_value(duplicate_keys, "status")
# → "active"          single mode: first match wins (order of dict.values())

_search_nested_value(duplicate_keys, "status", return_all=True)
# → ["active", "expired"]    all matches found across siblings


# ─── 8. Circular reference (old code would hit RecursionError) ────────────────

_search_nested_value(circular, "name")
# → _SENTINEL         ✅ no crash, gracefully returns not-found

_search_nested_value(circular, "self")
# → _SENTINEL         ✅ detected the cycle, stopped safely


# ─── 9. return_all on simple field name ───────────────────────────────────────

multi = {
    "a": {"score": 10},
    "b": {"score": 20},
    "c": {"score": 30}
}

_search_nested_value(multi, "score", return_all=True)
# → [10, 20, 30]

_search_nested_value(multi, "score")
# → 10               single mode: first match only


# ─── 10. Primitives and edge cases ────────────────────────────────────────────

_search_nested_value(None, "field")
# → _SENTINEL         data itself is None

_search_nested_value({}, "field")
# → _SENTINEL         empty dict

_search_nested_value([], "field")
# → _SENTINEL         empty list

_search_nested_value("just a string", "field")
# → _SENTINEL         primitive data, nothing to search

_search_nested_value({"a": {"b": 0}}, "b")
# → 0                 ✅ value is 0 (falsy but valid), not _SENTINEL





Here are comprehensive examples covering all operators and edge cases:

# ─────────────────────────────────────────────
# EQUALS
# ─────────────────────────────────────────────
_evaluate_condition("hello", ConditionOperator.EQUALS, "hello")        # True  - exact string match
_evaluate_condition("hello", ConditionOperator.EQUALS, "world")        # False - string mismatch
_evaluate_condition(42, ConditionOperator.EQUALS, 42)                  # True  - exact int match
_evaluate_condition("42", ConditionOperator.EQUALS, 42)                # True  - coerced "42" -> 42
_evaluate_condition("abc", ConditionOperator.EQUALS, 42)               # False - coercion fails
_evaluate_condition(None, ConditionOperator.EQUALS, None)              # True  - both None
_evaluate_condition(None, ConditionOperator.EQUALS, "hello")           # False - None vs string
_evaluate_condition(True, ConditionOperator.EQUALS, True)              # True  - bool match
_evaluate_condition(False, ConditionOperator.EQUALS, True)             # False - bool mismatch

# ─────────────────────────────────────────────
# NOT_EQUALS
# ─────────────────────────────────────────────
_evaluate_condition("hello", ConditionOperator.NOT_EQUALS, "world")    # True  - different strings
_evaluate_condition("hello", ConditionOperator.NOT_EQUALS, "hello")    # False - same strings
_evaluate_condition("42", ConditionOperator.NOT_EQUALS, 42)            # False - coerced, equal
_evaluate_condition("abc", ConditionOperator.NOT_EQUALS, 42)           # True  - coercion fails, treated as not equal
_evaluate_condition(None, ConditionOperator.NOT_EQUALS, "hello")       # True  - None vs string

# ─────────────────────────────────────────────
# GREATER_THAN
# ─────────────────────────────────────────────
_evaluate_condition(10, ConditionOperator.GREATER_THAN, 5)             # True  - 10 > 5
_evaluate_condition(5, ConditionOperator.GREATER_THAN, 10)             # False - 5 > 10
_evaluate_condition(5, ConditionOperator.GREATER_THAN, 5)              # False - equal
_evaluate_condition("10", ConditionOperator.GREATER_THAN, 5)           # True  - coerced "10" -> 10
_evaluate_condition("abc", ConditionOperator.GREATER_THAN, 5)          # False - coercion fails
_evaluate_condition(None, ConditionOperator.GREATER_THAN, 5)           # False - None coercion fails

# ─────────────────────────────────────────────
# LESS_THAN
# ─────────────────────────────────────────────
_evaluate_condition(3, ConditionOperator.LESS_THAN, 10)                # True  - 3 < 10
_evaluate_condition(10, ConditionOperator.LESS_THAN, 3)                # False - 10 < 3
_evaluate_condition("3", ConditionOperator.LESS_THAN, 10)              # True  - coerced "3" -> 3
_evaluate_condition("abc", ConditionOperator.LESS_THAN, 10)            # False - coercion fails

# ─────────────────────────────────────────────
# GREATER_THAN_OR_EQUALS
# ─────────────────────────────────────────────
_evaluate_condition(10, ConditionOperator.GREATER_THAN_OR_EQUALS, 10)  # True  - equal
_evaluate_condition(11, ConditionOperator.GREATER_THAN_OR_EQUALS, 10)  # True  - greater
_evaluate_condition(9, ConditionOperator.GREATER_THAN_OR_EQUALS, 10)   # False - less
_evaluate_condition("10", ConditionOperator.GREATER_THAN_OR_EQUALS, 10) # True - coerced

# ─────────────────────────────────────────────
# LESS_THAN_OR_EQUALS
# ─────────────────────────────────────────────
_evaluate_condition(10, ConditionOperator.LESS_THAN_OR_EQUALS, 10)     # True  - equal
_evaluate_condition(9, ConditionOperator.LESS_THAN_OR_EQUALS, 10)      # True  - less
_evaluate_condition(11, ConditionOperator.LESS_THAN_OR_EQUALS, 10)     # False - greater
_evaluate_condition("9", ConditionOperator.LESS_THAN_OR_EQUALS, 10)    # True  - coerced

# ─────────────────────────────────────────────
# CONTAINS
# ─────────────────────────────────────────────
_evaluate_condition("hello world", ConditionOperator.CONTAINS, "world")         # True  - substring match
_evaluate_condition("hello world", ConditionOperator.CONTAINS, "xyz")           # False - no match
_evaluate_condition(["a", "b", "c"], ConditionOperator.CONTAINS, "b")           # True  - list contains
_evaluate_condition(["a", "b", "c"], ConditionOperator.CONTAINS, "z")           # False - not in list
_evaluate_condition(12345, ConditionOperator.CONTAINS, 23)                      # True  - fallback to str: "12345" contains "23"
_evaluate_condition(None, ConditionOperator.CONTAINS, "hello")                  # False - None fallback fails

# ─────────────────────────────────────────────
# NOT_CONTAINS
# ─────────────────────────────────────────────
_evaluate_condition("hello world", ConditionOperator.NOT_CONTAINS, "xyz")       # True  - not found
_evaluate_condition("hello world", ConditionOperator.NOT_CONTAINS, "world")     # False - found
_evaluate_condition(["a", "b"], ConditionOperator.NOT_CONTAINS, "c")            # True  - not in list
_evaluate_condition(12345, ConditionOperator.NOT_CONTAINS, 99)                  # True  - "12345" doesn't contain "99"

# ─────────────────────────────────────────────
# STARTS_WITH
# ─────────────────────────────────────────────
_evaluate_condition("hello world", ConditionOperator.STARTS_WITH, "hello")      # True  - starts with
_evaluate_condition("hello world", ConditionOperator.STARTS_WITH, "world")      # False - doesn't start with
_evaluate_condition(12345, ConditionOperator.STARTS_WITH, 12)                   # True  - "12345" starts with "12"
_evaluate_condition(None, ConditionOperator.STARTS_WITH, "he")                  # False - "None" doesn't start with "he"

# ─────────────────────────────────────────────
# ENDS_WITH
# ─────────────────────────────────────────────
_evaluate_condition("hello world", ConditionOperator.ENDS_WITH, "world")        # True  - ends with
_evaluate_condition("hello world", ConditionOperator.ENDS_WITH, "hello")        # False - doesn't end with
_evaluate_condition(12345, ConditionOperator.ENDS_WITH, 45)                     # True  - "12345" ends with "45"
_evaluate_condition(None, ConditionOperator.ENDS_WITH, "ld")                    # False - "None" doesn't end with "ld"

# ─────────────────────────────────────────────
# IN
# ─────────────────────────────────────────────
_evaluate_condition("b", ConditionOperator.IN, ["a", "b", "c"])                 # True  - in list
_evaluate_condition("z", ConditionOperator.IN, ["a", "b", "c"])                 # False - not in list
_evaluate_condition(2, ConditionOperator.IN, [1, 2, 3])                         # True  - int in list
_evaluate_condition("2", ConditionOperator.IN, [1, 2, 3])                       # True  - coerced "2" -> 2
_evaluate_condition("x", ConditionOperator.IN, [1, 2, 3])                       # False - coercion fails
_evaluate_condition(None, ConditionOperator.IN, [1, 2, 3])                      # False - None not in list
_evaluate_condition("b", ConditionOperator.IN, "abc")                           # True  - "b" in string "abc"

# ─────────────────────────────────────────────
# NOT_IN
# ─────────────────────────────────────────────
_evaluate_condition("z", ConditionOperator.NOT_IN, ["a", "b", "c"])             # True  - not in list
_evaluate_condition("b", ConditionOperator.NOT_IN, ["a", "b", "c"])             # False - in list
_evaluate_condition("2", ConditionOperator.NOT_IN, [1, 2, 3])                   # False - coerced "2" -> 2, found
_evaluate_condition("x", ConditionOperator.NOT_IN, [1, 2, 3])                   # True  - coercion fails, not found

# ─────────────────────────────────────────────
# BETWEEN
# ─────────────────────────────────────────────
_evaluate_condition(5, ConditionOperator.BETWEEN, [1, 10])                      # True  - 1 <= 5 <= 10
_evaluate_condition(1, ConditionOperator.BETWEEN, [1, 10])                      # True  - inclusive lower bound
_evaluate_condition(10, ConditionOperator.BETWEEN, [1, 10])                     # True  - inclusive upper bound
_evaluate_condition(0, ConditionOperator.BETWEEN, [1, 10])                      # False - below range
_evaluate_condition(11, ConditionOperator.BETWEEN, [1, 10])                     # False - above range
_evaluate_condition("5", ConditionOperator.BETWEEN, [1, 10])                    # True  - coerced "5" -> 5
_evaluate_condition("abc", ConditionOperator.BETWEEN, [1, 10])                  # False - coercion fails
_evaluate_condition(5, ConditionOperator.BETWEEN, None)                         # False - invalid expected_value

# ─────────────────────────────────────────────
# NOT_BETWEEN
# ─────────────────────────────────────────────
_evaluate_condition(0, ConditionOperator.NOT_BETWEEN, [1, 10])                  # True  - outside range
_evaluate_condition(11, ConditionOperator.NOT_BETWEEN, [1, 10])                 # True  - outside range
_evaluate_condition(5, ConditionOperator.NOT_BETWEEN, [1, 10])                  # False - inside range
_evaluate_condition("5", ConditionOperator.NOT_BETWEEN, [1, 10])                # False - coerced, inside range
_evaluate_condition("abc", ConditionOperator.NOT_BETWEEN, [1, 10])              # False - coercion fails

# ─────────────────────────────────────────────
# IS_NULL
# ─────────────────────────────────────────────
_evaluate_condition(None, ConditionOperator.IS_NULL, None)                      # True  - is None
_evaluate_condition("hello", ConditionOperator.IS_NULL, None)                   # False - not None
_evaluate_condition(0, ConditionOperator.IS_NULL, None)                         # False - 0 is not None
_evaluate_condition("", ConditionOperator.IS_NULL, None)                        # False - "" is not None
_evaluate_condition(False, ConditionOperator.IS_NULL, None)                     # False - False is not None

# ─────────────────────────────────────────────
# IS_NOT_NULL
# ─────────────────────────────────────────────
_evaluate_condition("hello", ConditionOperator.IS_NOT_NULL, None)               # True  - not None
_evaluate_condition(0, ConditionOperator.IS_NOT_NULL, None)                     # True  - 0 is not None
_evaluate_condition("", ConditionOperator.IS_NOT_NULL, None)                    # True  - "" is not None
_evaluate_condition(False, ConditionOperator.IS_NOT_NULL, None)                 # True  - False is not None
_evaluate_condition(None, ConditionOperator.IS_NOT_NULL, None)                  # False - is None

# ─────────────────────────────────────────────
# IS_EMPTY
# ─────────────────────────────────────────────
_evaluate_condition(None, ConditionOperator.IS_EMPTY, None)                     # True  - None is empty
_evaluate_condition("", ConditionOperator.IS_EMPTY, None)                       # True  - empty string
_evaluate_condition([], ConditionOperator.IS_EMPTY, None)                       # True  - empty list
_evaluate_condition({}, ConditionOperator.IS_EMPTY, None)                       # True  - empty dict
_evaluate_condition("hello", ConditionOperator.IS_EMPTY, None)                  # False - non-empty string
_evaluate_condition([1, 2], ConditionOperator.IS_EMPTY, None)                   # False - non-empty list
_evaluate_condition(0, ConditionOperator.IS_EMPTY, None)                        # False - int has no len
_evaluate_condition(False, ConditionOperator.IS_EMPTY, None)                    # False - bool has no len

# ─────────────────────────────────────────────
# IS_NOT_EMPTY
# ─────────────────────────────────────────────
_evaluate_condition("hello", ConditionOperator.IS_NOT_EMPTY, None)              # True  - non-empty string
_evaluate_condition([1, 2], ConditionOperator.IS_NOT_EMPTY, None)               # True  - non-empty list
_evaluate_condition(0, ConditionOperator.IS_NOT_EMPTY, None)                    # True  - int has no len, treated as non-empty
_evaluate_condition(False, ConditionOperator.IS_NOT_EMPTY, None)                # True  - bool has no len, treated as non-empty
_evaluate_condition("", ConditionOperator.IS_NOT_EMPTY, None)                   # False - empty string
_evaluate_condition([], ConditionOperator.IS_NOT_EMPTY, None)                   # False - empty list
_evaluate_condition(None, ConditionOperator.IS_NOT_EMPTY, None)                 # False - None