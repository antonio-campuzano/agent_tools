import pytest
from business_rule_editor_PoC.utils.bre_expression_normalizer import BreExpressionNormalizer as N

@pytest.mark.parametrize("input_expr,expected", [
    # --- Quoting / escaping ---
    # apostrophes inside double-quoted class must stay
    ('REGEXREPLACE($T, "[A-Za-z\'-]+", "")',
     'REGEXREPLACE($T, "[A-Za-z\'-]+", "")'),

    # single-quoted strings converted, preserving internal double quotes
    ("CONCATENATE('He said \"ok\"', ' done')",
     'CONCATENATE("He said \\"ok\\"", " done")'),

    # escaped apostrophe becomes plain apostrophe inside double quotes
    (r"CONCATENATE('Bob O\'Reilly', ' & Co.')",
     'CONCATENATE("Bob O\'Reilly", " & Co.")'),

    # unterminated single quote: treat rest as string; convert to double

    # JSON-ish payload remains valid and re-quoted
    ("CONCATENATE('{\"a\":1,\"b\":[2,3]}', 'x')",
     'CONCATENATE("{\\"a\\":1,\\"b\\":[2,3]}", "x")'),

    # --- Boolean comparisons: quoted/unquoted, casing, 1/0 ---
    ('$A = true', '$A'),
    ('$A = TRUE', '$A'),
    ('$A = 1', '$A'),
    ('$A = false', 'NOT($A)'),
    ('$A = FALSE', 'NOT($A)'),
    ('$A = 0', 'NOT($A)'),

    # quoted boolean numerals/words also rewrite
    ('$A = "true"', '$A'),
    ('$A = "0"', 'NOT($A)'),

    # preserve spacing/newlines around the comparison
    ("IF(\n  $A   =   false   \n, 'x','y')",
     'IF(\n  NOT($A)   \n, "x","y")'),

    # attribute via GETATTRIBUTEVALUE (with spaces)
    ('IF(GETATTRIBUTEVALUE( "Flag" ) = true, "Y", "N")',
     'IF(GETATTRIBUTEVALUE( "Flag" ), "Y", "N")'),

    # equality-like text inside a quoted string should not trigger rewrite
    ('CONCATENATE("flag=true", $A)', 'CONCATENATE("flag=true", $A)'),

    # token that only STARTS with true/false must not match
    ('$A = trueX', '$A = trueX'),
    ('$A = false_', '$A = false_'),

    # --- Non-supported LHS (already negated) should NOT rewrite
    ('IF(NOT($V) = false, "show", "hide")',
     'IF(NOT($V) = false, "show", "hide")'),

    # --- AND/OR function → infix (simple/mixed) ---
    ('AND($A, $B)', '($A AND $B)'),
    ('OR($A, $B, $C)', '($A OR $B OR $C)'),
    ('IF(OR($A, AND($B,$C)), "t", "f")', 'IF(($A OR ($B AND $C)), "t", "f")'),

    # ensure we do NOT touch true infix `) AND (` cases
    ('($A) AND ($B)', '($A) AND ($B)'),

    # ensure we DO rewrite function after infix predecessor
    ('($A) AND OR($B,$C)', '($A) AND ($B OR $C)'),

    # do not rewrite malformed single-arg function calls
    ('AND($A)', 'AND($A)'),
    ('OR(  )', 'OR(  )'),

    # --- Commas and nested parens in args ---
    ('OR(LEFT($X,2)="AB", RIGHT($Y,3)="XYZ")',
     '(LEFT($X,2)="AB" OR RIGHT($Y,3)="XYZ")'),

    # commas inside nested function should not split top-level incorrectly
    ('AND(CONCATENATE($A,",",$B)="X,Y", $C)',
     '(CONCATENATE($A,",",$B)="X,Y" AND $C)'),

    # --- Regex with brackets should be untouched ---
    (r'REGEXREPLACE($T, "^[A-Z]{2,4}\d+$", "")',
     r'REGEXREPLACE($T, "^[A-Z]{2,4}\d+$", "")'),
])
def test_more_edges(input_expr, expected):
    assert N.normalize(input_expr) == expected


def test_double_normalize_idempotent():
    expr = 'IF(($A AND ($B OR NOT($C))), CONCATENATE("ok", " done"), "no")'
    once = N.normalize(expr)
    twice = N.normalize(once)
    assert once == twice


@pytest.mark.parametrize("expr", [
    # Already clean inputs should remain unchanged
    'IF($A AND NOT($B), CONCATENATE("A", "B"), "C")',
    '($A) AND ($B OR $C)',
    'JOIN(",", $A, $B, $C)',
    'REGEXREPLACE($T, "^(Size)\\s*=\\s*(.*)$", "")',
])
def test_idempotence_stays_same(expr):
    assert N.normalize(expr) == expr
