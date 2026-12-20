import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
import requests

from cps.services import provider_settings
from provider import ForrigeBok

FIXTURES = Path(__file__).parent / "fixtures"
# Trimmed from a real API response: one work with a Norwegian and an English edition.
SNOMANNEN = json.loads((FIXTURES / "snomannen.json").read_text(encoding="utf-8"))
NO_WORKS = {"total": 0, "works": []}


@pytest.fixture(autouse=True)
def no_saved_settings(monkeypatch):
    monkeypatch.delenv("FORRIGEBOK_CONTACT_EMAIL", raising=False)
    provider_settings.set_values("forrigebok", {})
    yield
    provider_settings.set_values("forrigebok", {})


@pytest.fixture
def contact_email():
    provider_settings.set_values("forrigebok", {"contact_email": "books@example.org"})


def answer_with(requests_mock, payload):
    requests_mock.get(ForrigeBok.SEARCH_URL, json=payload)


def answer_with_work(requests_mock, work):
    answer_with(requests_mock, {"total": 1, "works": [work]})


def sent_params(requests_mock):
    return parse_qs(urlparse(requests_mock.last_request.url).query)


def test_search_without_contact_email_skips_the_request(requests_mock):
    answer_with(requests_mock, NO_WORKS)

    assert ForrigeBok().search("Snømannen") == []
    assert requests_mock.call_count == 0


def test_search_sends_client_identifier_with_stripped_email(requests_mock):
    provider_settings.set_values("forrigebok", {"contact_email": "books@example.org\n"})
    answer_with(requests_mock, NO_WORKS)

    ForrigeBok().search("Snømannen")

    sent = requests_mock.last_request.headers["client-identifier"]
    assert sent == "Calibre-Web Automated (books@example.org)"


def test_environment_variable_still_works_when_nothing_is_saved(monkeypatch, requests_mock):
    monkeypatch.setenv("FORRIGEBOK_CONTACT_EMAIL", "env@example.org")
    answer_with(requests_mock, NO_WORKS)

    ForrigeBok().search("Snømannen")

    assert requests_mock.last_request.headers["client-identifier"] == "Calibre-Web Automated (env@example.org)"


def test_saved_email_wins_over_the_environment(monkeypatch, requests_mock, contact_email):
    monkeypatch.setenv("FORRIGEBOK_CONTACT_EMAIL", "env@example.org")
    answer_with(requests_mock, NO_WORKS)

    ForrigeBok().search("Snømannen")

    assert requests_mock.last_request.headers["client-identifier"] == "Calibre-Web Automated (books@example.org)"


def test_contact_email_is_a_required_setting():
    field = next(f for f in ForrigeBok.settings_fields if f["key"] == "contact_email")
    assert field["required"] is True and field["type"] == "text"


def test_search_by_title_sends_truncated_query(requests_mock, contact_email):
    answer_with(requests_mock, NO_WORKS)
    long_query = "Jo Nesbø " + "x" * 60

    ForrigeBok().search(long_query)

    assert sent_params(requests_mock) == {"query": [long_query[:50]]}


@pytest.mark.parametrize(
    "query, expected_isbn",
    [
        ("9788203362446", "9788203362446"),
        ("978-82-03-36244-6", "9788203362446"),
        ("isbn: 978-82-03-36244-6", "9788203362446"),
        ("82 03 36244 x", "820336244X"),
    ],
)
def test_search_by_isbn_sends_isbn_parameter(requests_mock, contact_email, query, expected_isbn):
    answer_with(requests_mock, NO_WORKS)

    ForrigeBok().search(query)

    assert sent_params(requests_mock) == {"isbn": [expected_isbn]}


def test_search_by_title_returns_work_metadata_without_edition_details(requests_mock, contact_email):
    answer_with(requests_mock, SNOMANNEN)

    [match] = ForrigeBok().search("Snømannen")

    assert match.id == "1229429"
    assert match.title == "Snømannen"
    assert match.authors == ["Jo Nesbø"]
    assert match.url == "https://nestebok.no/verk/1229429"
    assert match.description == "Det er november og årets første snø har falt i Oslo."
    assert match.cover == "https://media.aja.bs.no/work-cover/thumbnail.jpg"
    assert match.tags == ["Krim", "Romaner", "Oslo", "Harry Hole (fiktiv person)"]
    assert match.publishedDate == "2007-01-01"
    assert match.identifiers == {"forrigebok": "1229429"}
    assert match.languages == []
    assert match.source.id == "forrigebok"


def test_search_by_isbn_adds_matching_edition_details(requests_mock, contact_email):
    answer_with(requests_mock, SNOMANNEN)

    [match] = ForrigeBok().search("978-82-03-36244-6")

    assert match.identifiers == {"forrigebok": "1229429", "isbn": "9788203362446"}
    assert match.languages == ["Norwegian Bokmål"]
    assert match.cover == "https://media.aja.bs.no/edition-cover/thumbnail.jpg"
    assert match.publishedDate == "2017-01-01"


def test_search_by_isbn_keeps_work_cover_when_edition_has_none(requests_mock, contact_email):
    answer_with(requests_mock, SNOMANNEN)

    [match] = ForrigeBok().search("9780099520276")

    assert match.languages == ["English"]
    assert match.cover == "https://media.aja.bs.no/work-cover/thumbnail.jpg"


def test_search_by_isbn_keeps_original_year_when_edition_year_is_not_plain(requests_mock, contact_email):
    answer_with_work(requests_mock, {
        "id": "44",
        "simplifiedPresentationMetadata": {"title": "Diktsamling", "originalYear": "1999"},
        "publications": [{"isbn": "9788200000002", "datePublished": "© 2019"}],
    })

    [match] = ForrigeBok().search("9788200000002")

    assert match.publishedDate == "1999-01-01"


def test_missing_cover_and_year_fall_back_to_defaults(requests_mock, contact_email):
    answer_with_work(requests_mock, {
        "id": "42",
        "simplifiedPresentationMetadata": {"title": "Uten omslag", "authors": None, "originalYear": None},
        "publications": [],
    })

    [match] = ForrigeBok().search("Uten omslag", generic_cover="generic.svg")

    assert match.cover == "generic.svg"
    assert match.authors == []
    assert match.tags == []
    assert match.publishedDate == ""


def test_nynorsk_with_parentheses_is_recognised(requests_mock, contact_email):
    answer_with_work(requests_mock, {
        "id": "45",
        "simplifiedPresentationMetadata": {"title": "Dikt"},
        "publications": [{"isbn": "9788200000003", "language": "Norsk (nynorsk)"}],
    })

    [match] = ForrigeBok().search("9788200000003")

    assert match.languages == ["Norwegian Nynorsk"]


def test_book_without_text_gets_no_linguistic_content(requests_mock, contact_email):
    answer_with_work(requests_mock, {
        "id": "46",
        "simplifiedPresentationMetadata": {"title": "Bildebok"},
        "publications": [{"isbn": "9788200000004", "language": "uten språklig innhold"}],
    })

    [match] = ForrigeBok().search("9788200000004")

    assert match.languages == ["No linguistic content"]


def test_unknown_language_name_gives_no_language(requests_mock, contact_email):
    answer_with_work(requests_mock, {
        "id": "43",
        "simplifiedPresentationMetadata": {"title": "Bildebok"},
        "publications": [{"isbn": "9788200000001", "language": "fantasispråk"}],
    })

    [match] = ForrigeBok().search("9788200000001")

    assert match.languages == []


@pytest.mark.parametrize("status_code", [403, 500])
def test_http_error_returns_empty_list(requests_mock, contact_email, status_code):
    requests_mock.get(ForrigeBok.SEARCH_URL, status_code=status_code)

    assert ForrigeBok().search("Snømannen") == []


def test_network_error_returns_empty_list(requests_mock, contact_email):
    requests_mock.get(ForrigeBok.SEARCH_URL, exc=requests.ConnectionError("connection refused"))

    assert ForrigeBok().search("Snømannen") == []


def test_inactive_provider_makes_no_requests(requests_mock, contact_email):
    answer_with(requests_mock, SNOMANNEN)
    provider = ForrigeBok()
    provider.set_status(False)

    assert provider.search("Snømannen") == []
    assert requests_mock.call_count == 0
