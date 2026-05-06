from plox.scanner import Scanner
from plox.parser import Parser
from plox.optimizer import ConstantFolder
from plox.ast_nodes import Binary, Literal, Variable


def parse_and_fold(src):
    stmts = Parser(Scanner(src).scan_tokens()).parse()
    return ConstantFolder().fold(stmts)


def test_fold_arithmetic():
    folded = parse_and_fold("var x = 1 + 2 * 3;")
    assert isinstance(folded[0].initializer, Literal)
    assert folded[0].initializer.value == 7


def test_fold_string_concat():
    folded = parse_and_fold('var s = "a" + "b";')
    assert isinstance(folded[0].initializer, Literal)
    assert folded[0].initializer.value == "ab"


def test_fold_unary_minus():
    folded = parse_and_fold("var x = -5;")
    assert isinstance(folded[0].initializer, Literal)
    assert folded[0].initializer.value == -5


def test_fold_skips_variable():
    # `a` is a variable reference, so we can't fold a + 2
    folded = parse_and_fold("var x = a + 2;")
    assert isinstance(folded[0].initializer, Binary)


def test_fold_does_not_change_semantics(capsys):
    # apply fold then run, output should match unfolded run
    from plox.interpreter import Interpreter
    from plox.resolver import Resolver
    src = "print 1 + 2 * 3;"
    interp = Interpreter()
    stmts = parse_and_fold(src)
    Resolver(interp).resolve(stmts)
    interp.interpret(stmts)
    assert capsys.readouterr().out == "7\n"
