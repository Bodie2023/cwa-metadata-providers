# CWA metadata providers

Extra metadata sources for [Calibre-Web Automated](https://github.com/crocodilestick/Calibre-Web-Automated), mostly for one country or language. CWA lists everything here under **Settings > Metadata > Community providers**, where an admin can install, update or remove them. No restart needed.

## For users

Install from the settings page. Each file is checked against `index.json` (pinned commit and sha256) before CWA saves it to `/config/metadata_providers/`.

A provider runs inside CWA with the same access as CWA itself, like a calibre plugin. Everything here is reviewed before it's merged, but install only the ones you need.

## Adding a provider

One folder per provider under `providers/<id>/`:

```
providers/bokkilden/
  provider.py        # one Metadata subclass
  meta.json          # name, description, languages, regions, author, version
  test_provider.py   # runs against recorded responses, no network
  fixtures/          # the recorded responses
```

The French, German, Czech, Chinese, Russian, Polish and Japanese providers here were built into CWA before 5.0 and moved out so a fresh install isn't full of sources most people never use. Installs that had one switched on get it from here automatically on upgrade.

Rules:

1. **One file.** `provider.py` subclasses `cps.services.Metadata.Metadata`, sets `__name__` and a unique `__id__` equal to the folder name, and implements `search(query, generic_cover, locale)` returning a list of `MetaRecord`.
2. **Only libraries CWA already ships:** the standard library, `requests`, `urllib3`, `lxml`, `beautifulsoup4`, `dateutil`, `html2text`, `markdown2`, `babel`, `flask_babel`, `chardet`/`cchardet`. Nothing to pip install. From CWA itself, import only `cps.services.Metadata` (read settings with `self.setting()`, see below), `cps.services.bookshop_metadata` (helpers for bookshop pages: schema.org parsing, ISBN and French dates), `cps.isoLanguages`, `cps.logger` and `cps.constants`; anything else in CWA can change without notice, and CI rejects it.
3. **Be polite to the site.** Use timeouts (`requests.get(..., timeout=(5, 20))`), no more than a few requests per search, and respect the site's terms.
4. **A recorded-response test.** `test_provider.py` replays saved HTML/JSON from `fixtures/` (for example with `requests-mock`), so CI never hits the site.
5. **You maintain it.** If the site changes and the provider breaks, it's marked `broken` in the index (installs stay, but it's greyed out) until someone fixes it.
6. **Retiring.** When CWA itself takes over a provider's job, set `"retired": "<what to use instead>"` in `meta.json`. It disappears from the install list, and installed copies show "now built in" with that text (no error).

`meta.json`:

```json
{
  "name": "Bokkilden",
  "description": "Norwegian bookshop: titles, authors, covers, ISBNs",
  "languages": ["nb", "nn"],
  "regions": ["NO"],
  "author": "your-github-name",
  "homepage": "https://www.bokkilden.no",
  "version": "1.0.0",
  "api_version": 1,
  "min_cwa": "5.0.0",
  "broken": false,
  "broken_reason": ""
}
```

Bump `version` with every change. See `providers/example/` for a minimal provider and test.

### Settings (API keys, contact addresses, options)

A provider that needs something from the admin declares it, and CWA shows a wrench next to the provider in Settings > Metadata that opens a popup with these fields. Don't read environment variables for this: most users never set them.

```python
class MyProvider(Metadata):
    __name__ = "My Provider"
    __id__ = "myprovider"
    settings_help = "A free API key raises the daily limit."   # shown above the fields
    settings_link = "https://example.org/account/api"         # "Get one here"
    settings_fields = [
        {"key": "api_key", "label": "API key", "type": "password", "recommended": True,
         "help": "Leave empty to search without a key."},
        {"key": "email", "label": "Contact email", "type": "text", "required": True},
        {"key": "region", "label": "Region", "type": "choice",
         "choices": [["eu", "Europe"], ["us", "Americas"]], "default": "eu"},
        {"key": "covers", "label": "Large covers", "type": "bool", "default": True},
    ]

    def search(self, query, generic_cover="", locale="en"):
        key = self.setting("api_key")   # saved value, else the field's default, else None
        ...
```

- Types: `text`, `password`, `bool`, `choice`, `number`. Passwords are never sent back to the browser.
- `required`: the provider can't search without it; the list shows **Needs setup** until it's filled in. `recommended`: it works without, with limits; the list shows **No key**.
- The popup has a **Test connection** button that runs one real search with the values typed in. For a better check, define `test_connection(self)` returning `(ok, message)`.
- In tests, set values with `cps.services.provider_settings.set_values("myprovider", {"api_key": "x"})` (see `providers/example/test_provider.py`).

## How the index is built

`index.json` is generated by CI on every push to `main` (`scripts/build_index.py`): one entry per folder, with the file's URL at that exact commit and its sha256. Don't edit it by hand.

## Licence

GPL-3.0-or-later, like CWA.
