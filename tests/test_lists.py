import pytest

from plox.scanner import Scanner
from plox.parser import Parser
from plox.interpreter import Interpreter
from plox.resolver import Resolver


def run(src, capsys):
    interp = Interpreter()
    stmts = Parser(Scanner(src).scan_tokens()).parse()
    Resolver(interp).resolve(stmts)
    interp.interpret(stmts)
    return capsys.readouterr().out


def test_list_basic(capsys):
    src = """
    var l = list();
    push(l, 10);
    push(l, 20);
    push(l, 30);
    print len(l);
    print get(l, 1);
    """
    assert run(src, capsys) == "3\n20\n"


def test_map(capsys):
    src = """
    fun double(x) { return x * 2; }
    var l = list();
    push(l, 1);
    push(l, 2);
    push(l, 3);
    var d = map(l, double);
    print get(d, 0);
    print get(d, 2);
    """
    assert run(src, capsys) == "2\n6\n"


def test_filter(capsys):
    src = """
    fun is_big(x) { return x > 5; }
    var l = list();
    push(l, 1);
    push(l, 7);
    push(l, 3);
    push(l, 10);
    var f = filter(l, is_big);
    print len(f);
    print get(f, 0);
    print get(f, 1);
    """
    assert run(src, capsys) == "2\n7\n10\n"


def test_reduce_sum(capsys):
    src = """
    fun add(a, b) { return a + b; }
    var l = list();
    push(l, 1); push(l, 2); push(l, 3); push(l, 4);
    print reduce(l, add);
    """
    assert run(src, capsys) == "10\n"


def test_reduce_empty_list_errors_cleanly():
    src = """
    var l = list();
    fun add(a, b) { return a + b; }
    reduce(l, add);
    """
    interp = Interpreter()
    stmts = Parser(Scanner(src).scan_tokens()).parse()
    Resolver(interp).resolve(stmts)
    with pytest.raises(RuntimeError, match="empty list"):
        interp.interpret(stmts)


def test_list_literal(capsys):
    src = """
    var l = [10, 20, 30];
    print len(l);
    print get(l, 1);
    """
    assert run(src, capsys) == "3\n20\n"


def test_indexing_get_and_set(capsys):
    src = """
    var l = [10, 20, 30];
    print l[0];
    print l[2];
    l[1] = 99;
    print l[1];
    """
    assert run(src, capsys) == "10\n30\n99\n"


def test_destructure_basic(capsys):
    src = """
    var [a, b, c] = [1, 2, 3];
    print a;
    print b;
    print c;
    """
    assert run(src, capsys) == "1\n2\n3\n"


def test_destructure_from_function_result(capsys):
    src = """
    fun pair(x, y) { return [x, y]; }
    var [first, second] = pair(10, 20);
    print first + second;
    """
    assert run(src, capsys) == "30\n"


def test_literal_in_hof_pipeline(capsys):
    src = """
    fun double(x) { return x * 2; }
    fun add(a, b) { return a + b; }
    print reduce(map([1, 2, 3, 4], double), add);
    """
    assert run(src, capsys) == "20\n"


def test_closure_capture_in_hof(capsys):
    # the function passed to map closes over n from outer scope
    src = """
    fun multiplier(n) {
      fun apply(x) { return x * n; }
      return apply;
    }
    var l = list();
    push(l, 1); push(l, 2); push(l, 3);
    var triple = multiplier(3);
    var t = map(l, triple);
    print get(t, 0);
    print get(t, 2);
    """
    assert run(src, capsys) == "3\n9\n"
