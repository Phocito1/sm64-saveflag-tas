"""S-01: which movement plans to use. The pan index of the first bad sound decides how the SECOND audio task derails (runs/fast/census.*.jsonl)."""


def index(x):
    """Pan index of a sound at camera-space x with |z| >= 22000 (scripts/rsp_pan_table.py)."""
    return int((x / 132000 + .5) * 10)


def first(pl):
    k = next((i for i in (1, 2) if pl["xs"][i] <= -79200), None)
    return (k, index(pl["xs"][k])) if k else (None, None)


def wanted(pl, filt, rng):
    if filt == "all":
        return True
    k, i = first(pl)
    if filt.startswith("not"):                       # census of classes not in the list, thinned
        return i is not None and i not in [-int(q) for q in filt[3:].split(",")]
    return i in [-int(q) for q in filt.split(",")]
