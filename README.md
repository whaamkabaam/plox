# plox

a tree-walking interpreter for the lox language, written in python.
this is my project for SE_03 concepts of programming languages.

based on bob nystrom's *crafting interpreters*, part 1 (chapters 4 to 13),
plus a few extensions: a native list type with `map` / `filter` / `reduce`,
reflection built-ins (`type_of`, `class_of`), and a small constant-folding pass.

## requires

python 3.11+

## run

```sh
python -m plox path/to/file.lox
```

## test

```sh
pytest
```

## what's in here

- `plox/scanner.py` — tokenises source text
- `plox/parser.py` — recursive-descent parser, builds the AST
- `plox/ast_nodes.py` — frozen dataclasses for expression and statement nodes
- `plox/resolver.py` — static scope resolution pass, fixes the closure-shadow bug from chapter 11
- `plox/optimizer.py` — small constant-folding pass
- `plox/interpreter.py` — tree-walking evaluator using python's `match` instead of the visitor pattern
- `plox/environment.py` — lexically scoped variable environments
- `plox/builtins.py` — native list type plus `map` / `filter` / `reduce`
- `tests/` — pytest, ~50 tests, plus end-to-end fixtures in `tests/fixtures/`

## examples

see `tests/fixtures/` for runnable lox programs:

- `fib.lox` — recursive fibonacci
- `inheritance.lox` — three-level inheritance with `super`
- `hof.lox` — filter + map + reduce pipeline
