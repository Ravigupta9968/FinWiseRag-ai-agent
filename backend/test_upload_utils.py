import pytest

from upload_utils import MAX_FILE_SIZE, validate_pdf

PDF = b"%PDF-1.7 test"


def test_valid_pdf():
    assert validate_pdf("report.pdf", PDF) == "report.pdf"


@pytest.mark.parametrize("name", ["../../evil.pdf", "..\\..\\evil.pdf"])
def test_path_is_removed(name):
    assert validate_pdf(name, PDF) == "evil.pdf"


@pytest.mark.parametrize(
    "name, data",
    [
        ("notes.txt", PDF),
        ("fake.pdf", b"hello"),
        ("big.pdf", PDF + b"0" * MAX_FILE_SIZE),
    ],
)
def test_bad_files_are_rejected(name, data):
    with pytest.raises(ValueError):
        validate_pdf(name, data)