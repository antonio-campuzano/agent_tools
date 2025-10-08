import pytest

from business_rule_editor_PoC.utils.backend_context_merge import BackendContextMergeService


def test_merge_functions_into_empty_blocks():
    prompt = "<BACKEND_CONTEXT>\n    <FUNCTIONS_SUMMARY></FUNCTIONS_SUMMARY>\n    <ATTRIBUTES_SUMMARY></ATTRIBUTES_SUMMARY>\n  </BACKEND_CONTEXT>"
    new_context = (
        "<BACKEND_CONTEXT>\n  <FUNCTIONS_SUMMARY>\n"
        "- JOIN: Joins up to 8 text strings into one string separated by a given value. Example: JOIN(\":\",\"Hello\",\"World\",\"!\").\n"
        "- CONCATENATE: Joins up to 8 text strings into one string. Example: CONCATENATE (\"Hello\",\" \",\"there\").\n"
        "- RTRIM: Removes all whitespace characters from the end of a text string.\n"
        "</FUNCTIONS_SUMMARY>\n</BACKEND_CONTEXT>"
    )

    merged = BackendContextMergeService.merge_backend_context(prompt, new_context)
    assert merged.count("<FUNCTIONS_SUMMARY>") == 1
    assert "- JOIN:" in merged
    assert "- CONCATENATE:" in merged
    assert "- RTRIM:" in merged
    assert "<ATTRIBUTES_SUMMARY>" in merged
    assert "</{tag}>" not in merged


def test_merge_attributes_into_existing_functions_block():
    prompt = (
        "<BACKEND_CONTEXT>\n<FUNCTIONS_SUMMARY>\n"
        "- JOIN: Joins text.\n"
        "- CONCATENATE: Combines text.\n"
        "</FUNCTIONS_SUMMARY>\n<ATTRIBUTES_SUMMARY></ATTRIBUTES_SUMMARY>\n</BACKEND_CONTEXT>"
    )
    new_context = (
        "<BACKEND_CONTEXT>\n  <ATTRIBUTES_SUMMARY>\n"
        "- ITEMTITLE: Inventory Details.\n"
        "- ITEMSKU: Inventory Details.\n"
        "- ITEMMAXPRICE: Pricing Info.\n"
        "</ATTRIBUTES_SUMMARY>\n</BACKEND_CONTEXT>"
    )

    merged = BackendContextMergeService.merge_backend_context(prompt, new_context)
    assert merged.count("<FUNCTIONS_SUMMARY>") == 1
    assert merged.count("<ATTRIBUTES_SUMMARY>") == 1
    assert "- ITEMTITLE:" in merged
    assert "- ITEMSKU:" in merged
    assert "- ITEMMAXPRICE:" in merged
    assert "</{tag}>" not in merged


def test_deduplicates_existing_functions():
    prompt = (
        "<BACKEND_CONTEXT>\n<FUNCTIONS_SUMMARY>\n"
        "- JOIN: Joins strings.\n"
        "</FUNCTIONS_SUMMARY>\n</BACKEND_CONTEXT>"
    )
    new_context = (
        "<BACKEND_CONTEXT>\n<FUNCTIONS_SUMMARY>\n"
        "- JOIN: Joins strings.\n"
        "- REPLACE: Replaces text.\n"
        "</FUNCTIONS_SUMMARY>\n</BACKEND_CONTEXT>"
    )

    merged = BackendContextMergeService.merge_backend_context(prompt, new_context)
    assert merged.count("- JOIN:") == 1
    assert "- REPLACE:" in merged
    assert merged.count("<FUNCTIONS_SUMMARY>") == 1


def test_collapses_multiple_existing_blocks():
    prompt = (
        "<BACKEND_CONTEXT>\n<FUNCTIONS_SUMMARY>\n"
        "- JOIN: Joins strings.\n"
        "</FUNCTIONS_SUMMARY>\n<FUNCTIONS_SUMMARY>\n"
        "- CONCATENATE: Combines text.\n"
        "</FUNCTIONS_SUMMARY>\n</BACKEND_CONTEXT>"
    )
    new_context = (
        "<BACKEND_CONTEXT>\n<FUNCTIONS_SUMMARY>\n"
        "- REPLACE: Replaces text.\n"
        "</FUNCTIONS_SUMMARY>\n</BACKEND_CONTEXT>"
    )

    merged = BackendContextMergeService.merge_backend_context(prompt, new_context)
    assert merged.count("<FUNCTIONS_SUMMARY>") == 1
    assert "- JOIN:" in merged
    assert "- CONCATENATE:" in merged
    assert "- REPLACE:" in merged


def test_adds_backend_context_if_missing():
    prompt = "<ROLE>Example</ROLE>"
    new_context = (
        "<BACKEND_CONTEXT>\n<FUNCTIONS_SUMMARY>\n"
        "- JOIN: Joins strings.\n"
        "</FUNCTIONS_SUMMARY>\n</BACKEND_CONTEXT>"
    )

    merged = BackendContextMergeService.merge_backend_context(prompt, new_context)
    assert "<BACKEND_CONTEXT>" in merged
    assert "- JOIN:" in merged


def test_merge_nothing_when_no_new_blocks():
    prompt = (
        "<BACKEND_CONTEXT>\n<FUNCTIONS_SUMMARY>\n"
        "- JOIN: Joins strings.\n"
        "</FUNCTIONS_SUMMARY>\n</BACKEND_CONTEXT>"
    )
    new_context = "<BACKEND_CONTEXT></BACKEND_CONTEXT>"
    merged = BackendContextMergeService.merge_backend_context(prompt, new_context)
    assert merged == prompt


def test_merge_both_blocks_together():
    prompt = (
        "<BACKEND_CONTEXT>\n<FUNCTIONS_SUMMARY></FUNCTIONS_SUMMARY>\n"
        "<ATTRIBUTES_SUMMARY></ATTRIBUTES_SUMMARY>\n</BACKEND_CONTEXT>"
    )
    new_context = (
        "<BACKEND_CONTEXT>\n<FUNCTIONS_SUMMARY>\n"
        "- JOIN: Joins text.\n"
        "</FUNCTIONS_SUMMARY>\n<ATTRIBUTES_SUMMARY>\n"
        "- ITEMTITLE: Inventory Details.\n"
        "</ATTRIBUTES_SUMMARY>\n</BACKEND_CONTEXT>"
    )

    merged = BackendContextMergeService.merge_backend_context(prompt, new_context)
    assert "- JOIN:" in merged
    assert "- ITEMTITLE:" in merged
    assert merged.count("<FUNCTIONS_SUMMARY>") == 1
    assert merged.count("<ATTRIBUTES_SUMMARY>") == 1
