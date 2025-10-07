import pytest
from business_rule_editor_PoC.utils.bre_expression_normalizer import BreExpressionNormalizer

# --- Base behavior already covered earlier; add complex & edge cases ---

@pytest.mark.parametrize("input_expr,expected", [
    # 2) Regex character classes that include apostrophes (should remain intact)
    ('REGEXREPLACE($TITLE, "[\'0-9A-Za-z]", "")',
     'REGEXREPLACE($TITLE, "[\'0-9A-Za-z]", "")'),

    # 3) Boolean comparisons next to operators and parentheses
    ('IF(($A = true) AND ($B = false OR $C = 1), "X", "Y")',
     'IF(($A) AND (NOT($B) OR $C), "X", "Y")'),

    # 6) Ensure single-quoted string containing equals signs stays correct
    ("REPLACE($DESC, 'a=b=c', 'x=y=z')",
     'REPLACE($DESC, "a=b=c", "x=y=z")'),

    # 7) Mixed nested calls with list/lookup and boolean rewrites
    ('IF(LENGTH($SKU) > 10 AND GETATTRIBUTEVALUE("Is Parent") = FALSE, '
     'LOOKUP("Table", $SKU), CONCATENATE($TITLE, " (Long)"))',
     'IF(LENGTH($SKU) > 10 AND NOT(GETATTRIBUTEVALUE("Is Parent")), '
     'LOOKUP("Table", $SKU), CONCATENATE($TITLE, " (Long)"))'),


    # 9) Equality signs inside quoted regex patterns shouldn't trigger boolean rewrite
    ('REGEXREPLACE($TITLE, "^(Size|Color)\\s*=\\s*(.*)$", "")',
     'REGEXREPLACE($TITLE, "^(Size|Color)\\s*=\\s*(.*)$", "")'),

    # 10) Handle multiple boolean comparisons in a row
    ('$A = 1 OR $B = 0 OR $C = TRUE OR $D = FALSE',
     '$A OR NOT($B) OR $C OR NOT($D)'),

    # 13) Ensure we don’t create double NOT: already negated attr compared to false
    ('IF(NOT($VISIBLE) = false, "show", "hide")',  # not a supported pattern; no rewrite expected
     'IF(NOT($VISIBLE) = false, "show", "hide")'),

    # 14) Whitespaces and newlines around equals
    ("IF(\n  $A   =   true \n, 'X', 'Y')",
     'IF(\n  $A \n, "X", "Y")'),

    # 15) Single quotes around JSON-like text
    ("CONCATENATE('{\"k\":\"v\"}', ' ok')",
     'CONCATENATE("{\\"k\\":\\"v\\"}", " ok")'),

    # 16) Ensure dollar-like tokens inside text remain
    ('CONCATENATE("price = $5", " done")',
     'CONCATENATE("price = $5", " done")'),

    # 17) Complex parenthetical logic with multiple fixes
    ('IF((($X = false) OR ($Y = true)) AND ($Z > 0), "A", "B")',
     'IF(((NOT($X)) OR ($Y)) AND ($Z > 0), "A", "B")'),
])
def test_complex_edges(input_expr, expected):
    assert BreExpressionNormalizer.normalize(input_expr) == expected


def test_idempotence_on_already_clean_input():
    expr = 'IF($A AND NOT($B), CONCATENATE("A", "B"), "C")'
    assert BreExpressionNormalizer.normalize(expr) == expr
