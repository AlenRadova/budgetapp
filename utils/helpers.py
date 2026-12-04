"""Helper generik yang tidak spesifik ke satu domain (project/item/dll)."""


def _to_float(val, default=0):
    try:
        if val is None or val == "":
            return default
        return float(val)
    except (TypeError, ValueError):
        return default
