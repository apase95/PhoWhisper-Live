"""Separate display cleanup from the versioned Live beta scoring policy."""

import unicodedata


def normalize_display(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def normalize_for_scoring(text: str) -> str:
    text = normalize_display(text).casefold()
    result = []
    for i, char in enumerate(text):
        before = text[i - 1] if i else " "
        after = text[i + 1] if i + 1 < len(text) else " "
        numeric_separator = (
            char in ".,/:–-" and before.isdecimal() and after.isdecimal()
        )
        numeric_sign = char in "+−-" and not before.isalnum() and after.isdecimal()
        numeric_percent = char == "%" and before.isdecimal()
        if (unicodedata.category(char).startswith("P") or char in "+−") and not (
            numeric_separator or numeric_sign or numeric_percent
        ):
            result.append(" ")
        else:
            result.append(char)
    return normalize_display("".join(result))
