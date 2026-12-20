from bs4 import BeautifulSoup as BS
import requests_mock as rm

from provider import LesLibraires, LesLibrairesParser


def test_identity():
    assert LesLibraires.__id__ == "leslibraires"


def test_no_results_page_gives_no_records(requests_mock):
    """A store that finds nothing (empty page, empty JSON) must not raise."""
    requests_mock.register_uri(rm.ANY, rm.ANY, text="<html><body></body></html>", headers={"Content-Type": "text/html"})
    records = LesLibraires().search("zzqx no such book 000", "", "en")
    assert not records


def test_leslibraires_series_title():
    soup = BS("""<h1 itemprop="name"><a href="/serie/dune">Dune</a> 6 - La maison des mères</h1>
    <span itemprop="author">Frank Herbert</span><span itemprop="publisher">Robert Laffont</span>
    <span itemprop="datePublished">2 septembre 2021</span><span itemprop="isbn">978-2-221-25234-5</span>
    <img src="//abc.b-cdn.net/cover.jpg">""", "html.parser")

    match = LesLibrairesParser(soup, LesLibraires()).parse("https://example.org/livre", "generic.svg", "en")

    assert match.title == "La maison des mères"
    assert (match.series, match.series_index) == ("Dune", 6.0)
    assert match.publishedDate == "2021-09-02"
    assert match.identifiers == {"isbn": "9782221252345"}
    assert match.cover == "https://abc.b-cdn.net/cover.jpg"
