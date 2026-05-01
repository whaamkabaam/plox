from plox.scanner import Scanner
from plox.parser import Parser
from plox.ast_nodes import Binary, Grouping, Literal, Unary


def parse(source):
    # parser now returns a list of statements
    # for these tests we just want the inner expression
    stmts = Parser(Scanner(source + ";").scan_tokens()).parse()
    return stmts[0].expression


def sexp(expr):
    match expr:
        case Binary(left, op, right):
            return f"({op.lexeme} {sexp(left)} {sexp(right)})"
        case Unary(op, right):
            return f"({op.lexeme} {sexp(right)})"
        case Grouping(inner):
            return f"(group {sexp(inner)})"
        case Literal(v):
            return repr(v)
    return "?"


def test_simple_addition():
    assert sexp(parse("1 + 2")) == "(+ 1.0 2.0)"


def test_precedence_mul_over_add():
    assert sexp(parse("1 + 2 * 3")) == "(+ 1.0 (* 2.0 3.0))"


def test_grouping_changes_order():
    assert sexp(parse("(1 + 2) * 3")) == "(* (group (+ 1.0 2.0)) 3.0)"


def test_unary_minus():
    assert sexp(parse("-5")) == "(- 5.0)"


def test_unary_stacked():
    assert sexp(parse("!!true")) == "(! (! True))"


def test_string_literal():
    assert sexp(parse('"hi"')) == "'hi'"


def test_comparison():
    assert sexp(parse("1 < 2")) == "(< 1.0 2.0)"


def test_equality():
    assert sexp(parse("1 == 2")) == "(== 1.0 2.0)"
