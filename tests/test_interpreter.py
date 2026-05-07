import pytest

from plox.scanner import Scanner
from plox.parser import Parser
from plox.interpreter import Interpreter
from plox.resolver import Resolver
from plox.errors import LoxRuntimeError


def run(src, capsys):
    interp = Interpreter()
    stmts = Parser(Scanner(src).scan_tokens()).parse()
    Resolver(interp).resolve(stmts)
    interp.interpret(stmts)
    return capsys.readouterr().out


def test_arithmetic(capsys):
    assert run("print 1 + 2;", capsys) == "3\n"


def test_subtraction_left_associative(capsys):
    # 5 - 1 - 2 must parse as (5 - 1) - 2 = 2, not 5 - (1 - 2) = 6
    assert run("print 5 - 1 - 2;", capsys) == "2\n"


def test_var_lookup(capsys):
    assert run("var x = 5; print x;", capsys) == "5\n"


def test_assignment(capsys):
    assert run("var x = 5; x = 10; print x;", capsys) == "10\n"


def test_block_shadow(capsys):
    src = "var x = 1; { var x = 2; print x; } print x;"
    assert run(src, capsys) == "2\n1\n"


def test_if_true(capsys):
    assert run('if (true) print "a"; else print "b";', capsys) == "a\n"


def test_if_false(capsys):
    assert run('if (false) print "a"; else print "b";', capsys) == "b\n"


def test_while(capsys):
    src = "var i = 1; while (i <= 3) { print i; i = i + 1; }"
    assert run(src, capsys) == "1\n2\n3\n"


def test_or_short_circuits_to_operand(capsys):
    # nil is falsy so we fall through; right operand is returned
    assert run('print nil or "default";', capsys) == "default\n"


def test_zero_is_truthy(capsys):
    assert run('if (0) print "yes"; else print "no";', capsys) == "yes\n"


def test_empty_string_is_truthy(capsys):
    assert run('if ("") print "yes"; else print "no";', capsys) == "yes\n"


def test_or_with_zero_returns_zero(capsys):
    # 0 is truthy in Lox, so or short-circuits and returns 0
    assert run('print 0 or "x";', capsys) == "0\n"


def test_function_call(capsys):
    assert run('fun greet(name) { print "hi " + name; } greet("F");', capsys) == "hi F\n"


def test_recursion_fib(capsys):
    src = """
    fun fib(n) {
      if (n <= 1) return n;
      return fib(n - 1) + fib(n - 2);
    }
    print fib(10);
    """
    assert run(src, capsys) == "55\n"


def test_closure_counter(capsys):
    src = """
    fun makeCounter() {
      var count = 0;
      fun inc() { count = count + 1; return count; }
      return inc;
    }
    var c = makeCounter();
    print c();
    print c();
    print c();
    """
    assert run(src, capsys) == "1\n2\n3\n"


def test_native_clock(capsys):
    src = 'var t = clock(); if (t > 0) print "ok"; else print "bad";'
    assert run(src, capsys) == "ok\n"


def test_anonymous_function_in_var(capsys):
    src = """
    var sq = fun (x) { return x * x; };
    print sq(5);
    """
    assert run(src, capsys) == "25\n"


def test_anonymous_function_as_call_arg(capsys):
    src = """
    var l = [1, 2, 3];
    var d = map(l, fun (x) { return x * 2; });
    print d[0];
    print d[2];
    """
    assert run(src, capsys) == "2\n6\n"


def test_division_by_zero_raises_lox_error():
    interp = Interpreter()
    stmts = Parser(Scanner("print 1 / 0;").scan_tokens()).parse()
    Resolver(interp).resolve(stmts)
    with pytest.raises(LoxRuntimeError, match="division by zero"):
        interp.interpret(stmts)


def test_string_plus_number_raises_lox_error():
    interp = Interpreter()
    stmts = Parser(Scanner('print "a" + 1;').scan_tokens()).parse()
    Resolver(interp).resolve(stmts)
    with pytest.raises(LoxRuntimeError, match="two numbers or two strings"):
        interp.interpret(stmts)


def test_minus_on_string_raises_lox_error():
    interp = Interpreter()
    stmts = Parser(Scanner('print "a" - 1;').scan_tokens()).parse()
    Resolver(interp).resolve(stmts)
    with pytest.raises(LoxRuntimeError, match="must be numbers"):
        interp.interpret(stmts)


def test_unary_minus_on_string_raises_lox_error():
    interp = Interpreter()
    stmts = Parser(Scanner('print -"a";').scan_tokens()).parse()
    Resolver(interp).resolve(stmts)
    with pytest.raises(LoxRuntimeError, match="must be a number"):
        interp.interpret(stmts)


def test_return_outside_function_errors():
    interp = Interpreter()
    stmts = Parser(Scanner("return 1;").scan_tokens()).parse()
    with pytest.raises(LoxRuntimeError, match="top-level"):
        Resolver(interp).resolve(stmts)


def test_this_outside_class_errors():
    interp = Interpreter()
    stmts = Parser(Scanner("print this;").scan_tokens()).parse()
    with pytest.raises(LoxRuntimeError, match="'this'"):
        Resolver(interp).resolve(stmts)


def test_super_in_class_without_superclass_errors():
    interp = Interpreter()
    src = "class A { foo() { super.foo(); } }"
    stmts = Parser(Scanner(src).scan_tokens()).parse()
    with pytest.raises(LoxRuntimeError, match="'super'"):
        Resolver(interp).resolve(stmts)


def test_return_value_from_init_errors():
    interp = Interpreter()
    src = "class A { init() { return 5; } }"
    stmts = Parser(Scanner(src).scan_tokens()).parse()
    with pytest.raises(LoxRuntimeError, match="initializer"):
        Resolver(interp).resolve(stmts)


def test_self_reference_in_var_init_errors():
    # in Lox, `var a = a;` is a use-before-init in its own initializer
    # and the resolver must reject it
    src = "{ var a = a; }"
    interp = Interpreter()
    stmts = Parser(Scanner(src).scan_tokens()).parse()
    with pytest.raises(RuntimeError, match="own initializer"):
        Resolver(interp).resolve(stmts)


def test_inheritance_method_lookup(capsys):
    src = """
    class A {
      foo() { print "A.foo"; }
    }
    class B < A {}
    B().foo();
    """
    assert run(src, capsys) == "A.foo\n"


def test_super_method_call(capsys):
    src = """
    class A { foo() { print "A.foo"; } }
    class B < A {
      foo() {
        super.foo();
        print "B.foo";
      }
    }
    B().foo();
    """
    assert run(src, capsys) == "A.foo\nB.foo\n"


def test_super_three_levels_deep(capsys):
    # super resolves lexically: super.foo() in B.foo always means A.foo,
    # whether B was instantiated directly or as part of a C-extends-B chain
    src = """
    class A { foo() { print "A"; } }
    class B < A { foo() { super.foo(); print "B"; } }
    class C < B { foo() { super.foo(); print "C"; } }
    C().foo();
    """
    assert run(src, capsys) == "A\nB\nC\n"


def test_type_of_returns_correct_strings(capsys):
    assert run('print type_of(42);', capsys) == "number\n"
    assert run('print type_of("x");', capsys) == "string\n"
    assert run('print type_of(nil);', capsys) == "nil\n"
    assert run('print type_of(true);', capsys) == "boolean\n"


def test_class_of_returns_class(capsys):
    src = """
    class Pet {}
    var p = Pet();
    print class_of(p) == Pet;
    """
    assert run(src, capsys) == "true\n"


def test_init_returns_this_on_bare_return(capsys):
    # bare `return;` inside init must still return the instance
    src = """
    class Foo {
      init() { return; }
    }
    var x = Foo();
    print x.init();
    """
    assert run(src, capsys) == "Foo instance\n"


def test_closure_resolves_to_lexical_scope(capsys):
    # the canonical chapter-11 closure-shadow bug:
    # show() should capture `a` lexically (= "global"), not the
    # later-introduced inner `a`. without the resolver, the
    # second call would print "block".
    src = """
    var a = "global";
    {
      fun show() { print a; }
      show();
      var a = "block";
      show();
    }
    """
    assert run(src, capsys) == "global\nglobal\n"
