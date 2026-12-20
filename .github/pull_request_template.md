<!-- Adding or changing a provider? See README "Adding a provider". -->

- [ ] One folder `providers/<id>/` with `provider.py`, `meta.json`, `test_provider.py`, `fixtures/`
- [ ] `__id__` equals the folder name
- [ ] Only standard library, requests, lxml, bs4, dateutil
- [ ] Requests have timeouts; a search makes only a few requests
- [ ] `version` bumped in `meta.json`
