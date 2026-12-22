"""Text files are UTF-8; a BOM is skipped, and LF and CRLF read alike."""

import re


def read_lines(path):
    with open(path, "rb") as file:
        text = file.read().decode("utf-8-sig", errors="replace")
    if not text:
        return []
    return re.split(r"\r?\n", text.rstrip("\r\n"))
