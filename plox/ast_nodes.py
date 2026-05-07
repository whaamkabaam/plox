from __future__ import annotations

from dataclasses import dataclass

from plox.tokens import Token


class Expr:
    pass


@dataclass(frozen=True)
class Binary(Expr):
    left: Expr
    operator: Token
    right: Expr


@dataclass(frozen=True)
class Grouping(Expr):
    expression: Expr


@dataclass(frozen=True)
class Literal(Expr):
    value: object


@dataclass(frozen=True)
class Unary(Expr):
    operator: Token
    right: Expr


@dataclass(frozen=True)
class Variable(Expr):
    name: Token


@dataclass(frozen=True)
class Assign(Expr):
    name: Token
    value: Expr


@dataclass(frozen=True)
class Logical(Expr):
    left: Expr
    operator: Token
    right: Expr


@dataclass(frozen=True)
class Call(Expr):
    callee: Expr
    paren: Token
    arguments: list


@dataclass(frozen=True)
class Get(Expr):
    object: Expr
    name: Token


@dataclass(frozen=True)
class Set(Expr):
    object: Expr
    name: Token
    value: Expr


@dataclass(frozen=True)
class This(Expr):
    keyword: Token


@dataclass(frozen=True)
class Super(Expr):
    keyword: Token
    method: Token


@dataclass(frozen=True)
class ListLiteral(Expr):
    bracket: Token
    elements: list


@dataclass(frozen=True)
class IndexGet(Expr):
    object: Expr
    bracket: Token
    index: Expr


@dataclass(frozen=True)
class IndexSet(Expr):
    object: Expr
    bracket: Token
    index: Expr
    value: Expr


@dataclass(frozen=True)
class Lambda(Expr):
    params: list  # list of Tokens
    body: list    # list of Stmts


class Stmt:
    pass


@dataclass(frozen=True)
class Print(Stmt):
    expression: Expr


@dataclass(frozen=True)
class Expression(Stmt):
    expression: Expr


@dataclass(frozen=True)
class Var(Stmt):
    name: Token
    initializer: object


@dataclass(frozen=True)
class VarDestructure(Stmt):
    names: list  # list of Tokens
    initializer: Expr


@dataclass(frozen=True)
class Block(Stmt):
    statements: list


@dataclass(frozen=True)
class If(Stmt):
    condition: Expr
    then_branch: Stmt
    else_branch: object  # Stmt or None


@dataclass(frozen=True)
class While(Stmt):
    condition: Expr
    body: Stmt


@dataclass(frozen=True)
class Function(Stmt):
    name: Token
    params: list
    body: list


@dataclass(frozen=True)
class Return(Stmt):
    keyword: Token
    value: object


@dataclass(frozen=True)
class Class(Stmt):
    name: Token
    superclass: object  # Variable expr or None
    methods: list
