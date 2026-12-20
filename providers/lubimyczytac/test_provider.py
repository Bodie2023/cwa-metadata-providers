import requests_mock as rm

from lxml.html import fromstring

from provider import LubimyCzytac, LubimyCzytacParser


def test_identity():
    assert LubimyCzytac.__id__ == "lubimyczytac"


def test_no_results_page_gives_no_records(requests_mock):
    """A store that finds nothing (empty page, empty JSON) must not raise."""
    requests_mock.register_uri(rm.ANY, rm.ANY, text="<html><body></body></html>", headers={"Content-Type": "text/html"})
    records = LubimyCzytac().search("zzqx no such book 000", "", "en")
    assert not records


def test_parse_tags_returns_empty_list_when_book_has_no_tags():
    parser = LubimyCzytacParser(
        root=fromstring("<html><body><section class='container book'></section></body></html>"),
        metadata=LubimyCzytac(),
    )

    assert parser._parse_tags() == []
