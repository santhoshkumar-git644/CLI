import json

from core.documents.doc_indexer import DocumentParser


def test_document_parser_missing(tmp_path):
    assert DocumentParser.extract_text(tmp_path / "missing.pdf") == ""

def test_document_parser_json(tmp_path):
    f = tmp_path / "test.json"
    f.write_text(json.dumps({"key": "value"}))
    text = DocumentParser.extract_text(f)
    assert "value" in text

def test_document_parser_csv(tmp_path):
    f = tmp_path / "test.csv"
    f.write_text("a,b,c\n1,2,3")
    text = DocumentParser.extract_text(f)
    assert "1 2 3" in text

def test_document_parser_html(tmp_path):
    f = tmp_path / "test.html"
    f.write_text("<html><body><h1>Hello World</h1></body></html>")
    text = DocumentParser.extract_text(f)
    assert "Hello World" in text
