import sys
import xml.etree.ElementTree as ET
import pytest
import ebookonix

def test_onixproduct_escapes_titles():
    r = ebookonix.onix_product(
        "http://example.com/book.epub",
        "Examples & stuff")
    assert "Examples &amp; stuff" in r

@pytest.fixture()
def command_line(monkeypatch, capsys):
    def run(*options):
        monkeypatch.setattr(sys, "argv", [
            "ebookonix", "--sender", "Example Press", "--contact", "Editor",
            "--url", "https://example.org/book.epub", "--title", "Examples",
            "--code", "ISBN=9780306406157", *options])
        ebookonix.main()
        return ET.fromstring(capsys.readouterr().out)
    return run

def test_command_line_required_options_only(command_line):
    xml = command_line()
    assert xml.find(".//{*}NoContributor") is not None
    assert xml.find(".//{*}Subject") is None

@pytest.mark.parametrize("name,tag,flags", [
    ("Sam Taylor", "PersonName", []),
    ("Tides & Shores", "CorporateName", ["--authorIsCorporate"])])
def test_command_line_author_and_date(command_line, name, tag, flags):
    xml = command_line("--author", name, *flags, "--date", "20241231",
                       "--bisacHeadings", "FIC000000,FIC019000")
    assert xml.findtext(".//{*}Contributor/{*}" + tag) == name
    assert xml.findtext(".//{*}PublishingDate/{*}Date") == "20241231"
    assert xml.findtext(".//{*}CopyrightYear") == "2024"
    assert [s.text for s in xml.findall(".//{*}SubjectCode")] == ["FIC000000", "FIC019000"]

def test_command_line_keywords_without_dewey(command_line):
    xml = command_line("--keywords", "sea; shore")
    assert xml.findtext(".//{*}SubjectSchemeIdentifier") == "20"
    assert xml.findtext(".//{*}SubjectHeadingText") == "sea; shore"

def test_command_line_dewey_without_keywords(command_line):
    xml = command_line("--deweyCode", "823", "--deweyTxt", "English fiction")
    assert [s.text for s in xml.findall(".//{*}SubjectSchemeIdentifier")] == ["01"]

@pytest.mark.parametrize("issn,expected", [
    ("2049-3630", "9772049363002"),
    ("0378-5955", "9770378595002"),
    ("2434-561X", "9772434561006"),
    ("2434-561x", "9772434561006"),
    ("0028-0836", "9770028083002"),
    ("1932-6203", "9771932620000"),
])
def test_ensure_issn_is_13_valid(issn, expected):
    assert ebookonix.ensureIssnIs13(issn) == expected

@pytest.mark.parametrize("issn", ["2049-3631", "0378-5950", "2434-5610"])
def test_ensure_issn_is_13_invalid_checksum(issn):
    with pytest.raises(Exception, match="wrong ISSN-8 checksum"):
        ebookonix.ensureIssnIs13(issn)
