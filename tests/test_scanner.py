from plox.scanner import Scanner
from plox.tokens import TokenType


def types(src):
    return [t.type for t in Scanner(src).scan_tokens()]


def test_single_chars():
    assert types("(){};,") == [
        TokenType.LEFT_PAREN, TokenType.RIGHT_PAREN,
        TokenType.LEFT_BRACE, TokenType.RIGHT_BRACE,
        TokenType.SEMICOLON, TokenType.COMMA,
        TokenType.EOF,
    ]


def test_multi_char_ops():
    assert types("== != <= >=") == [
        TokenType.EQUAL_EQUAL, TokenType.BANG_EQUAL,
        TokenType.LESS_EQUAL, TokenType.GREATER_EQUAL,
        TokenType.EOF,
    ]


def test_string_literal():
    toks = Scanner('"hello world"').scan_tokens()
    assert toks[0].type == TokenType.STRING
    assert toks[0].literal == "hello world"


def test_number_literal():
    toks = Scanner("3.14").scan_tokens()
    assert toks[0].type == TokenType.NUMBER
    assert toks[0].literal == 3.14


def test_trailing_dot_not_consumed():
    # 123. should be NUMBER then DOT, not NUMBER 123.
    assert types("123.") == [TokenType.NUMBER, TokenType.DOT, TokenType.EOF]


def test_keywords():
    assert types("var nil true false") == [
        TokenType.VAR, TokenType.NIL, TokenType.TRUE, TokenType.FALSE,
        TokenType.EOF,
    ]


def test_line_tracking():
    src = "+\n-\n// skip me\n*"
    toks = Scanner(src).scan_tokens()
    assert toks[0].line == 1  # +
    assert toks[1].line == 2  # -
    assert toks[2].line == 4  # *
