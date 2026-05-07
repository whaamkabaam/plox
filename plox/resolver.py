from plox.tokens import TokenType
from plox.ast_nodes import (
    Expr, Binary, Grouping, Literal, Unary, Variable, Assign, Logical, Call,
    Get, Set, This, Super, ListLiteral, IndexGet, IndexSet, Lambda,
    Stmt, Print, Expression, Var, VarDestructure, Block, If, While,
    Function, Return, Class,
)


class Resolver:
    def __init__(self, interpreter):
        self.interpreter = interpreter
        self.scopes = []  # stack of dicts: name -> defined?

    def resolve(self, statements):
        for s in statements:
            self._resolve_stmt(s)

    def _begin_scope(self):
        self.scopes.append({})

    def _end_scope(self):
        self.scopes.pop()

    def _declare(self, name):
        if not self.scopes:
            return
        self.scopes[-1][name.lexeme] = False

    def _define(self, name):
        if not self.scopes:
            return
        self.scopes[-1][name.lexeme] = True

    def _resolve_local(self, expr, name):
        for i in range(len(self.scopes) - 1, -1, -1):
            if name.lexeme in self.scopes[i]:
                hop = len(self.scopes) - 1 - i
                self.interpreter.resolve(expr, hop)
                return
        # not found in any local scope; treated as global at runtime

    def _resolve_function(self, fn):
        self._begin_scope()
        for param in fn.params:
            self._declare(param)
            self._define(param)
        self.resolve(fn.body)
        self._end_scope()

    def _resolve_stmt(self, stmt):
        match stmt:
            case Block(statements):
                self._begin_scope()
                self.resolve(statements)
                self._end_scope()
            case Var(name, initializer):
                self._declare(name)
                if initializer is not None:
                    self._resolve_expr(initializer)
                self._define(name)
            case VarDestructure(names, initializer):
                for n in names:
                    self._declare(n)
                self._resolve_expr(initializer)
                for n in names:
                    self._define(n)
            case Function(name, _, _):
                self._declare(name)
                self._define(name)
                self._resolve_function(stmt)
            case Class(name, superclass, methods):
                self._declare(name)
                self._define(name)
                if superclass is not None:
                    self._resolve_expr(superclass)
                    self._begin_scope()
                    self.scopes[-1]["super"] = True
                self._begin_scope()
                self.scopes[-1]["this"] = True
                for method in methods:
                    self._resolve_function(method)
                self._end_scope()
                if superclass is not None:
                    self._end_scope()
            case Expression(expr):
                self._resolve_expr(expr)
            case If(condition, then_branch, else_branch):
                self._resolve_expr(condition)
                self._resolve_stmt(then_branch)
                if else_branch is not None:
                    self._resolve_stmt(else_branch)
            case Print(expr):
                self._resolve_expr(expr)
            case Return(_, value):
                if value is not None:
                    self._resolve_expr(value)
            case While(condition, body):
                self._resolve_expr(condition)
                self._resolve_stmt(body)

    def _resolve_expr(self, expr):
        match expr:
            case Variable(name):
                if self.scopes and self.scopes[-1].get(name.lexeme) is False:
                    raise RuntimeError(
                        f"can't read local variable '{name.lexeme}' in its own initializer"
                    )
                self._resolve_local(expr, name)
            case Assign(name, value):
                self._resolve_expr(value)
                self._resolve_local(expr, name)
            case Binary(left, _, right):
                self._resolve_expr(left)
                self._resolve_expr(right)
            case Call(callee, _, arguments):
                self._resolve_expr(callee)
                for arg in arguments:
                    self._resolve_expr(arg)
            case Grouping(inner):
                self._resolve_expr(inner)
            case Literal(_):
                pass
            case Logical(left, _, right):
                self._resolve_expr(left)
                self._resolve_expr(right)
            case Unary(_, right):
                self._resolve_expr(right)
            case Get(object, _):
                self._resolve_expr(object)
            case Set(object, _, value):
                self._resolve_expr(value)
                self._resolve_expr(object)
            case This(keyword):
                self._resolve_local(expr, keyword)
            case Super(keyword, _):
                self._resolve_local(expr, keyword)
            case ListLiteral(_, elements):
                for e in elements:
                    self._resolve_expr(e)
            case IndexGet(obj, _, index):
                self._resolve_expr(obj)
                self._resolve_expr(index)
            case IndexSet(obj, _, index, value):
                self._resolve_expr(obj)
                self._resolve_expr(index)
                self._resolve_expr(value)
            case Lambda(params, body):
                self._begin_scope()
                for p in params:
                    self._declare(p)
                    self._define(p)
                self.resolve(body)
                self._end_scope()
