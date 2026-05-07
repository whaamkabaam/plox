import sys

from plox.scanner import Scanner
from plox.parser import Parser
from plox.optimizer import ConstantFolder
from plox.resolver import Resolver
from plox.interpreter import Interpreter


def run_file(path):
    with open(path) as f:
        source = f.read()
    try:
        interp = Interpreter()
        tokens = Scanner(source).scan_tokens()
        stmts = Parser(tokens).parse()
        stmts = ConstantFolder().fold(stmts)
        Resolver(interp).resolve(stmts)
        interp.interpret(stmts)
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(70)


def main():
    if len(sys.argv) < 2:
        print("usage: python -m plox <file>")
        sys.exit(1)
    run_file(sys.argv[1])


if __name__ == "__main__":
    main()
