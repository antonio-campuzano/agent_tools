import pytest
from business_rule_editor_PoC.utils.bre_function_extractor import BreFunctionExtractor as F

@pytest.mark.parametrize("expr,expected", [
    # --- Simple single function ---
    ('IF($A, "x", "y")', ['IF']),
    ('concat($A, $B)', ['CONCAT']),  # case-insensitive

    # --- Multiple top-level functions ---
    ('CONCATENATE($A, $B, $C)', ['CONCATENATE']),
    ('JOIN(",", CONCATENATE($A, " - ", $B))', ['JOIN', 'CONCATENATE']),

    # --- Deeply nested ---
    ('IF(AND($A, OR($B, $C)), "X", "Y")', ['IF', 'AND', 'OR']),
    ('JOIN(",", IFTOOLONG(CONCATENATE($X, $Y), 255, "No Title"))',
     ['JOIN', 'IFTOOLONG', 'CONCATENATE']),

    # --- Functions inside strings should be ignored ---
    ('CONCATENATE("IF($A)", "AND($B)")', ['CONCATENATE']),
    ('"JOIN($A,$B)"', []),
    ("'CONCATENATE($A,$B)'", []),

    # --- Escaped quotes inside string ---
    (r'REPLACE($T, "He said \"IF($A)\"", "")', ['REPLACE']),

    # --- Mixed case, underscores, numerals ---
    ('My_Func1($A) + OtherFunc2($B)', ['MY_FUNC1', 'OTHERFUNC2']),

    # --- Malformed / edge cases ---
    ('NOT_A_FUNCTION $A', []),
    ('FUNC_NO_PAREN $A', []),
    ('FUNC(', ['FUNC']),  # partial is still detected syntactically
    ('IF ( OR ( $A, $B ) )', ['IF', 'OR']),  # whitespace tolerance

    # --- Ensure skip inside complex string spans ---
    ('CONCATENATE("regex(abc)", REPLACE($A, "foo(bar)", ""))',
     ['CONCATENATE', 'REPLACE']),

    # --- Attribute-like $VAR or GETATTRIBUTEVALUE detection ---
    ('GETATTRIBUTEVALUE("Flag")', ['GETATTRIBUTEVALUE']),
    ('IF(GETATTRIBUTEVALUE("x") = TRUE, "yes", "no")',
     ['IF', 'GETATTRIBUTEVALUE']),
])
def test_function_extraction(expr, expected):
    result = F.extract_functions(expr)
    assert result == expected


@pytest.mark.parametrize("expr,count", [
    ('IF($A, "x", "y")', 1),
    ('JOIN(",", CONCATENATE($A, " - ", $B))', 2),
    ('IF(AND($A, OR($B, $C)), "X", "Y")', 3),
    ('"IF($A)"', 0),
    ('REGEXREPLACE($T, "foo(bar)", "")', 1),
])
def test_function_count(expr, count):
    assert F.count_functions(expr) == count


def test_idempotence_and_consistency():
    expr = 'JOIN(",", IF(AND($A, OR($B, $C)), "X", "Y"))'
    names = F.extract_functions(expr)
    # count_functions must match length of extract_functions
    assert F.count_functions(expr) == len(names)
    # repeated extraction must be deterministic
    assert names == F.extract_functions(expr)
