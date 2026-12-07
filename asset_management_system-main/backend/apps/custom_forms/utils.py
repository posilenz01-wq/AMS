"""
Utility helpers for the custom_forms app.
"""


def wrap_mobile_schema_response(serializer_data, model_cls: type) -> dict:
    """
    Wrap a serializer's data payload together with the entity's CF form schema
    for mobile clients that cannot make two separate API calls.

    Parameters
    ----------
    serializer_data :
        The ``.data`` output of a DRF serializer (a dict or OrderedDict).
    model_cls : type
        The model class whose ``get_form_schema()`` should be called.
        Must mix in ``CustomFieldSchemaMixin``.

    Returns
    -------
    dict
        ``{"data": <serializer_data>, "schema": <form_schema>}``
    """
    return {
        "data": serializer_data,
        "schema": model_cls.get_form_schema(include_options=True),
    }
