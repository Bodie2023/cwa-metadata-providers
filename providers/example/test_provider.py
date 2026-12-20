import json
from pathlib import Path

from provider import Example, SEARCH_URL

FIXTURES = Path(__file__).parent / "fixtures"


def test_search_maps_results(requests_mock):
    requests_mock.get(SEARCH_URL, json=json.loads((FIXTURES / "search.json").read_text()))
    records = Example().search("kristin")
    assert records[0].title == "Kristin Lavransdatter"
    assert records[0].authors == ["Sigrid Undset"]
    assert records[0].identifiers == {"isbn": "9780143039167"}
