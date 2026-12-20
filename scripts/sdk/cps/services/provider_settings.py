# SPDX-License-Identifier: GPL-3.0-or-later
"""Test stand-in for CWA's provider settings (cps/services/provider_settings.py).

In CWA an admin fills in a provider's settings_fields from the wrench next to it in
Settings > Metadata, and self.setting(key) returns what they saved. In tests, set the
values here:

    from cps.services import provider_settings
    provider_settings.set_values("myprovider", {"api_key": "test-key"})

and clear them with provider_settings.set_values("myprovider", {}).
"""

_values = {}


def set_values(provider_id, values):
    _values[provider_id] = dict(values or {})


def value(provider, key):
    saved = _values.get(getattr(provider, "__id__", ""), {})
    if saved.get(key) not in (None, ""):
        return saved[key]
    for field in getattr(provider, "settings_fields", None) or []:
        if isinstance(field, dict) and field.get("key") == key:
            return field.get("default")
    return None
