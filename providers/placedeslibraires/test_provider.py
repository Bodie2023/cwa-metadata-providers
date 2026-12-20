import requests_mock as rm

from provider import PlaceDesLibraires


def test_identity():
    assert PlaceDesLibraires.__id__ == "placedeslibraires"


def test_no_results_page_gives_no_records(requests_mock):
    """A store that finds nothing (empty page, empty JSON) must not raise."""
    requests_mock.register_uri(rm.ANY, rm.ANY, text="<html><body></body></html>", headers={"Content-Type": "text/html"})
    records = PlaceDesLibraires().search("zzqx no such book 000", "", "en")
    assert not records
