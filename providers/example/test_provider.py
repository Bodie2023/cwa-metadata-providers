import json
from pathlib import Path

from cps.services import provider_settings
from provider import Example, SEARCH_URL

FIXTURES = Path(__file__).parent / "fixtures"


def test_search_maps_results(requests_mock):
    requests_mock.get(SEARCH_URL, json=json.loads((FIXTURES / "search.json").read_text()))
    records = Example().search("kristin")
    assert records[0].title == "Kristin Lavransdatter"
    assert records[0].authors == ["Sigrid Undset"]
    assert records[0].identifiers == {"isbn": "9780143039167"}


def test_settings_go_into_the_request(requests_mock):
    requests_mock.get(SEARCH_URL, json={"docs": []})
    Example().search("kristin")
    assert requests_mock.last_request.qs["limit"] == ["10"]  # the field's default
    provider_settings.set_values("example", {"email": "me@example.org", "limit": "5"})
    try:
        Example().search("kristin")
        assert requests_mock.last_request.qs["limit"] == ["5"]
        assert requests_mock.last_request.headers["User-Agent"] == "Calibre-Web-Automated (me@example.org)"
    finally:
        provider_settings.set_values("example", {})
