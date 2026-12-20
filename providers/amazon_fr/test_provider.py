import requests_mock as rm

from provider import AmazonFr


def test_identity():
    assert AmazonFr.__id__ == "amazon_fr"


def test_no_results_page_gives_no_records(requests_mock):
    """A store that finds nothing (empty page, empty JSON) must not raise."""
    requests_mock.register_uri(rm.ANY, rm.ANY, text="<html><body></body></html>", headers={"Content-Type": "text/html"})
    records = AmazonFr().search("zzqx no such book 000", "", "en")
    assert not records


def test_amazon_fr_asin_from_links():
    assert AmazonFr._asin_from_link("https://www.amazon.fr/Myst%C3%A8res/dp/B0D78D8NB5/ref=sr_1_1") == "B0D78D8NB5"
    assert AmazonFr._asin_from_link("b0cxkgkxrk") == "B0CXKGKXRK"
    assert AmazonFr._asin_from_link("Dune Frank Herbert") is None
