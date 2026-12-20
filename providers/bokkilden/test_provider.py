import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
import requests

from provider import Bokkilden, isbn10_to_isbn13

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


# Trimmed from real produktinfo.json responses. One person gives an object, several give a list.
SNOMANNEN = fixture("snomannen.json")
TVUNGET = fixture("tvunget.json")
NOT_FOUND = fixture("not_found.json")

MINIMAL_PRODUCT = {
    "status": "OK",
    "produktId": 1,
    "harProduktbilde": False,
    "produktdetaljer": {
        "bokpost": {
            "produktId": "1",
            "isbn": "9788200000002",
            "tittel": {"content": "Uten detaljer"},
            "produktUrl": "/boeker/uten-detaljer/produkt.do?produktId=1",
        }
    },
}


def search_result(*product_ids):
    hits = []
    for product_id in product_ids:
        hits.append({"produktId": product_id, "isbn": "", "tittel": "", "produkttype": "Bok"})
    return {"status": "OK", "sokeresultat": hits, "sokeresultat_antall": len(hits)}


def request_body(request):
    return json.loads(parse_qs(urlparse(request.url).query)["json"][0])


def answer(requests_mock, search=None, products=None):
    """Answers search and product calls from canned payloads; a missing product is a 404."""
    products = products or {}

    def product_response(request, context):
        body = request_body(request)
        key = body.get("isbn") or body.get("produktId")
        if key not in products:
            context.status_code = 404
            return {}
        return products[key]

    requests_mock.get(Bokkilden.SEARCH_URL, json=search)
    requests_mock.get(Bokkilden.PRODUCT_URL, json=product_response)


def calls(requests_mock):
    made = []
    for request in requests_mock.request_history:
        made.append((urlparse(request.url).path.rsplit("/", 1)[-1], request_body(request)))
    return made


def test_isbn10_to_isbn13():
    assert isbn10_to_isbn13("820336244X") == "9788203362446"
    assert isbn10_to_isbn13("9788203362446") == "9788203362446"


def test_search_by_isbn_fetches_the_product_directly(requests_mock):
    answer(requests_mock, products={"9788203362446": SNOMANNEN})

    [match] = Bokkilden().search("isbn: 978-82-03-36244-6")

    assert calls(requests_mock) == [
        ("produktinfo.json", {"butikkId": "AK", "mediumType": "W", "isbn": "9788203362446"})
    ]
    assert match.title == "Snømannen"


def test_search_by_isbn10_asks_for_isbn13(requests_mock):
    answer(requests_mock, products={"9788203362446": SNOMANNEN})

    Bokkilden().search("82-03-36244-x")

    assert calls(requests_mock)[0][1]["isbn"] == "9788203362446"


def test_product_with_single_author_becomes_meta_record(requests_mock):
    answer(requests_mock, products={"9788203362446": SNOMANNEN})

    [match] = Bokkilden().search("9788203362446")

    assert match.id == "9788203362446"
    assert match.authors == ["Jo Nesbø"]
    assert match.url == "https://www.bokkilden.no/thrillere/snoemannen-jo-nesboe/produkt.do?produktId=14878540"
    assert match.cover == "https://www.bokkilden.no/servlet/VisBildeServlet?produktId=14878540&width=1200&format=jpg"
    assert match.description == "Førstebetjent Harry Hole har mottatt et anonymt brev."
    assert match.publisher == "Aschehoug"
    assert match.publishedDate == "2017-01-01"
    assert match.rating == 4
    assert match.languages == ["Norwegian Bokmål"]
    assert (match.series, match.series_index) == ("Harry Hole", 7.0)
    assert match.tags == ["Thrillere", "Krim: politi", "Oslo"]
    assert match.identifiers == {"isbn": "9788203362446"}
    assert match.source.id == "bokkilden"


def test_translators_are_not_authors_and_qualifier_tags_are_skipped(requests_mock):
    answer(requests_mock, products={"9788205631724": TVUNGET})

    [match] = Bokkilden().search("9788205631724")

    assert match.authors == ["Camilla Läckberg", "Anna Bågstam"]
    assert match.tags == ["Krim med kvinnelige hovedpersoner", "Stockholm"]
    assert (match.series, match.series_index) == ("Spesialenheten", 1.0)


def test_missing_optional_fields_fall_back_to_defaults(requests_mock):
    answer(requests_mock, products={"9788200000002": MINIMAL_PRODUCT})

    [match] = Bokkilden().search("9788200000002", generic_cover="generic.svg")

    assert match.title == "Uten detaljer"
    assert match.authors == []
    assert match.description == ""
    assert match.publishedDate == ""
    assert match.rating == 0
    assert match.languages == []
    assert (match.series, match.series_index) == (None, 0)
    assert match.tags == []
    assert match.cover == "generic.svg"


def test_unknown_language_gives_no_language(requests_mock):
    product = json.loads(json.dumps(MINIMAL_PRODUCT))
    product["produktdetaljer"]["bokpost"]["spraak"] = "Fantasispråk"
    answer(requests_mock, products={"9788200000002": product})

    [match] = Bokkilden().search("9788200000002")

    assert match.languages == []


def test_nynorsk_is_recognised(requests_mock):
    product = json.loads(json.dumps(MINIMAL_PRODUCT))
    product["produktdetaljer"]["bokpost"]["spraak"] = "Nynorsk"
    answer(requests_mock, products={"9788200000002": product})

    [match] = Bokkilden().search("9788200000002")

    assert match.languages == ["Norwegian Nynorsk"]


def test_unknown_isbn_returns_empty_list(requests_mock):
    answer(requests_mock, products={"9788205999999": NOT_FOUND})

    assert Bokkilden().search("9788205999999") == []


def test_search_by_text_fetches_each_hit_in_order(requests_mock):
    answer(
        requests_mock,
        search=search_result(229498762, 14878540),
        products={229498762: TVUNGET, 14878540: SNOMANNEN},
    )

    matches = Bokkilden().search("  krim  ")

    assert calls(requests_mock)[0] == ("sok.json", {"butikkId": "AK", "mediumType": "W", "soketekst": "krim"})
    assert [match.title for match in matches] == ["Tvunget til taushet", "Snømannen"]


def test_search_by_text_fetches_at_most_five_products(requests_mock):
    answer(requests_mock, search=search_result(1, 2, 3, 4, 5, 6, 7))

    Bokkilden().search("krim")

    product_calls = [call for call in calls(requests_mock) if call[0] == "produktinfo.json"]
    assert len(product_calls) == 5


def test_search_without_hits_returns_empty_list(requests_mock):
    answer(requests_mock, search=search_result())

    assert Bokkilden().search("zzqqxx") == []
    assert len(calls(requests_mock)) == 1


def test_network_error_returns_empty_list(requests_mock):
    requests_mock.get(Bokkilden.SEARCH_URL, exc=requests.ConnectionError("connection refused"))

    assert Bokkilden().search("krim") == []


def test_inactive_provider_makes_no_requests(requests_mock):
    answer(requests_mock, products={"9788203362446": SNOMANNEN})
    provider = Bokkilden()
    provider.set_status(False)

    assert provider.search("9788203362446") == []
    assert requests_mock.call_count == 0
