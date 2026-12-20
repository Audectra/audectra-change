"""Text files are UTF-8 without a BOM when written; a BOM is skipped when
read, and LF and CRLF read alike."""

import re


def read_lines(path):
    with open(path, "rb") as file:
        text = file.read().decode("utf-8-sig", errors="replace")
    if not text:
        return []
    return re.split(r"\r?\n", text.rstrip("\r\n"))


def write_text(path, text):
    with open(path, "wb") as file:
        file.write(text.encode("utf-8"))
