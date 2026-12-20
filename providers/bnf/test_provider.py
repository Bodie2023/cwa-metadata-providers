from lxml import etree
import requests_mock as rm

from provider import BnF, UnimarcRecordParser


def test_identity():
    assert BnF.__id__ == "bnf"


def test_no_results_page_gives_no_records(requests_mock):
    """A store that finds nothing (empty page, empty JSON) must not raise."""
    requests_mock.register_uri(rm.ANY, rm.ANY, text="<html><body></body></html>", headers={"Content-Type": "text/html"})
    records = BnF().search("zzqx no such book 000", "", "en")
    assert not records


def test_bnf_unimarc_record():
    record = etree.fromstring("""<mxc:record xmlns:mxc="info:lc/xmlns/marcxchange-v2">
      <mxc:controlfield tag="003">http://catalogue.bnf.fr/ark:/12148/cb46958734r</mxc:controlfield>
      <mxc:datafield tag="010"><mxc:subfield code="a">978-2-266-32048-1</mxc:subfield></mxc:datafield>
      <mxc:datafield tag="101"><mxc:subfield code="a">fre</mxc:subfield></mxc:datafield>
      <mxc:datafield tag="200"><mxc:subfield code="a">Dune</mxc:subfield><mxc:subfield code="e">roman</mxc:subfield></mxc:datafield>
      <mxc:datafield tag="214"><mxc:subfield code="c">Pocket</mxc:subfield><mxc:subfield code="d">DL 2022</mxc:subfield></mxc:datafield>
      <mxc:datafield tag="461"><mxc:subfield code="t">Le cycle de Dune</mxc:subfield><mxc:subfield code="v">1</mxc:subfield></mxc:datafield>
      <mxc:datafield tag="700"><mxc:subfield code="a">Herbert</mxc:subfield><mxc:subfield code="b">Frank</mxc:subfield></mxc:datafield>
      <mxc:datafield tag="702"><mxc:subfield code="a">Demuth</mxc:subfield><mxc:subfield code="b">Michel</mxc:subfield><mxc:subfield code="4">730</mxc:subfield></mxc:datafield>
    </mxc:record>""")

    match = UnimarcRecordParser(record, BnF()).parse("generic.svg", "en")

    assert match.title == "Dune : roman"
    assert match.authors == ["Frank Herbert"]
    assert match.publisher == "Pocket"
    assert match.publishedDate == "2022-01-01"
    assert match.identifiers == {"isbn": "9782266320481", "bnf": "cb46958734r"}
    assert match.languages == ["French"]
    assert (match.series, match.series_index) == ("Le cycle de Dune", 1.0)
