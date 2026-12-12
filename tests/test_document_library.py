from unittest.mock import Mock
import json
import pytest
from document_library import Library, extract, preview, answer, MAX_FILE


@pytest.fixture
def lib(tmp_path):
    return Library(tmp_path / "library.sqlite3")


A = {"name": "Alice"}
B = {"name": "Bob"}
CONFIG = lambda: "test-nvidia-model"


def test_persistence_search_and_owner_isolation(lib):
    item = lib.add(A, "manual.txt", b"Inspect the conveyor every 30 days.")
    assert Library(lib.path).list(A) == [item]
    assert lib.list(B) == []
    assert lib.search(B, "conveyor") == []
    found = lib.search({"name": "ALICE"}, "conveyor inspection")
    assert found[0]["document_id"] == item["id"]
    assert found[0]["location"] == "Text"
    assert found[0]["ref"] == 1
    assert "30 days" in found[0]["excerpt"]
    assert not lib.remove(B, item["id"])
    assert lib.remove(A, item["id"])
    assert lib.search(A, "conveyor") == []


@pytest.mark.parametrize("name,data", [
    ("bad.exe", b"test"), ("empty.txt", b""),
    ("bad.txt", b"\xff"), ("big.txt", b"x"*(MAX_FILE+1)),
    ("blank.md", b"   "), ("big.md", b"x"*200001),
])
def test_invalid_files(name, data):
    with pytest.raises(ValueError):
        extract(name, data)


def test_duplicate_isolation(lib):
    lib.add(A,"a.md",b"Technical note.")
    with pytest.raises(ValueError):
        lib.add(A,"b.txt",b"Technical note.")
    assert lib.add(B,"b.txt",b"Technical note.")


def test_no_match_no_cloud(lib):
    lib.add(A,"manual.txt",b"Conveyor inspection.")
    p = preview(lib,A,"unrelated",CONFIG)
    invoke = Mock()
    assert p["sources"] == []
    with pytest.raises(ValueError):
        answer(lib,A,dict(question=p["question"],approval=p["approval"],consent=True),CONFIG,invoke)
    invoke.assert_not_called()


def test_explicit_approval_and_exact_payload(lib):
    lib.add(A,"private-name.txt",b"Inspect conveyor every 30 days.")
    p = preview(lib,A,"conveyor",CONFIG)
    invoke = Mock(return_value="Every 30 days [1].")
    body = dict(question=p["question"],approval=p["approval"],consent=False)
    with pytest.raises(ValueError):
        answer(lib,A,body,CONFIG,invoke)
    invoke.assert_not_called()
    body["consent"] = True
    result = answer(lib,A,body,CONFIG,invoke)
    assert result["answer"] == "Every 30 days [1]."
    assert result["sources"] == p["sources"]
    invoke.assert_called_once()
    prompt = json.loads(invoke.call_args.args[0])
    assert prompt == {"question":p["question"],"excerpts":[{"ref":1,"text":p["sources"][0]["excerpt"]}]}
    assert invoke.call_args.kwargs["provider"] == "nvidia"
    assert "private-name" not in invoke.call_args.args[0]


def test_stale_preview_and_other_operator_rejected(lib):
    item = lib.add(A,"note.txt",b"Conveyor inspection.")
    p = preview(lib,A,"conveyor",CONFIG)
    body = dict(question=p["question"],approval=p["approval"],consent=True)
    invoke = Mock()
    for session, config in [(B, CONFIG), (A, lambda:"changed"), (A, lambda:None)]:
        with pytest.raises(ValueError):
            answer(lib,session,body,config,invoke)
    lib.remove(A,item["id"])
    with pytest.raises(ValueError):
        answer(lib,A,body,CONFIG,invoke)
    invoke.assert_not_called()


def test_provider_failure_releases_lock(lib):
    lib.add(A,"a.txt",b"Conveyor inspection.")
    p = preview(lib,A,"conveyor",CONFIG)
    body = dict(question=p["question"],approval=p["approval"],consent=True)
    with pytest.raises(RuntimeError):
        answer(lib,A,body,CONFIG,Mock(side_effect=RuntimeError("provider failed")))
    assert answer(lib,A,body,CONFIG,Mock(return_value="Inspect [1]."))["answer"]


def test_docx_text_layer():
    from docx import Document
    from io import BytesIO
    doc = Document()
    doc.add_paragraph("Calibration interval is 90 days.")
    raw = BytesIO()
    doc.save(raw)
    assert extract("manual.docx",raw.getvalue()) == [("Paragraph 1","Calibration interval is 90 days.")]


def test_blank_pdf_rejected():
    from pypdf import PdfWriter
    from io import BytesIO
    doc = PdfWriter()
    doc.add_blank_page(width=200,height=200)
    raw = BytesIO()
    doc.write(raw)
    with pytest.raises(ValueError):
        extract("blank.pdf",raw.getvalue())


def test_pdf_page_reference():
    from pypdf import PdfWriter
    from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
    from io import BytesIO
    writer = PdfWriter()
    page = writer.add_blank_page(width=200,height=200)
    font = DictionaryObject({NameObject("/Type"):NameObject("/Font"),
                             NameObject("/Subtype"):NameObject("/Type1"),
                             NameObject("/BaseFont"):NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"):DictionaryObject({NameObject("/F1"):writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 10 100 Td (Inspect motor every 14 days.) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    assert extract("manual.pdf",output.getvalue()) == [("Page 1","Inspect motor every 14 days.")]


def test_guest_cannot_access_library(lib):
    with pytest.raises(PermissionError):
        lib.list(None)
    with pytest.raises(PermissionError):
        lib.add({}, "note.txt", b"private text")
    with pytest.raises(PermissionError):
        lib.search(None, "text")
    with pytest.raises(PermissionError):
        lib.remove(None, "missing")
