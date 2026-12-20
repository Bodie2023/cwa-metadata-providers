"""Test stand-in for CWA's cps.isoLanguages (the real one ships with CWA)."""
try:
    import pycountry
except ImportError:  # pragma: no cover
    pycountry = None


def _lookup(code):
    if not pycountry or not code:
        return None
    code = str(code).lower()
    for key in ("alpha_3", "alpha_2", "bibliographic"):
        try:
            hit = pycountry.languages.get(**{key: code})
        except (KeyError, LookupError):
            hit = None
        if hit:
            return hit
    return None


def get_lang3(lang):
    hit = _lookup(lang)
    return hit.alpha_3 if hit else lang


def get_language_name(locale, lang_code):
    hit = _lookup(lang_code)
    return hit.name if hit else lang_code
