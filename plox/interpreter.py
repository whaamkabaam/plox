from plox.tokens import Token, TokenType
from plox.ast_nodes import (
    Expr, Binary, Grouping, Literal, Unary, Variable, Assign, Logical,
    Stmt, Print, Expression, Var, Block, If, While,
)
from plox.environment import Environment


class Interpreter:
    def __init__(self):
        self.environment = Environment()

    def interpret(self, statements):
        for stmt in statements:
            self._execute(stmt)

    def _execute(self, stmt):
        match stmt:
            case Print(expr):
                value = self._evaluate(expr)
                print(self._stringify(value))
            case Expression(expr):
                self._evaluate(expr)
            case Var(name, initializer):
                value = None if initializer is None else self._evaluate(initializer)
                self.environment.define(name.lexeme, value)
            case Block(statements):
                previous = self.environment
                self.environment = Environment(previous)
                for s in statements:
                    self._execute(s)
                self.environment = previous
            case If(condition, then_branch, else_branch):
                if self._is_truthy(self._evaluate(condition)):
                    self._execute(then_branch)
                elif else_branch is not None:
                    self._execute(else_branch)
            case While(condition, body):
                while self._is_truthy(self._evaluate(condition)):
                    self._execute(body)

    def _evaluate(self, expr):
        match expr:
            case Literal(value):
                return value
            case Variable(name):
                return self.environment.get(name.lexeme)
            case Assign(name, value_expr):
                v = self._evaluate(value_expr)
                self.environment.assign(name.lexeme, v)
                return v
            case Logical(left, op, right):
                lv = self._evaluate(left)
                if op.type == TokenType.OR:
                    if self._is_truthy(lv):
                        return lv
                else:
                    if not self._is_truthy(lv):
                        return lv
                return self._evaluate(right)
            case Grouping(inner):
                return self._evaluate(inner)
            case Unary(op, right):
                rv = self._evaluate(right)
                if op.type == TokenType.MINUS:
                    return -rv
                if op.type == TokenType.BANG:
                    return not self._is_truthy(rv)
            case Binary(left, op, right):
                lv = self._evaluate(left)
                rv = self._evaluate(right)
                t = op.type
                if t == TokenType.PLUS:
                    return lv + rv
                if t == TokenType.MINUS:
                    return lv - rv
                if t == TokenType.STAR:
                    return lv * rv
                if t == TokenType.SLASH:
                    return lv / rv
                if t == TokenType.GREATER:
                    return lv > rv
                if t == TokenType.GREATER_EQUAL:
                    return lv >= rv
                if t == TokenType.LESS:
                    return lv < rv
                if t == TokenType.LESS_EQUAL:
                    return lv <= rv
                if t == TokenType.EQUAL_EQUAL:
                    return self._is_equal(lv, rv)
                if t == TokenType.BANG_EQUAL:
                    return not self._is_equal(lv, rv)
        raise RuntimeError(f"unknown expression {expr}")

    def _is_truthy(self, value):
        # Lox: only nil and false are falsy. 0 and "" are truthy.
        if value is None:
            return False
        if value is False:
            return False
        return True

    def _is_equal(self, a, b):
        return a == b

    def _stringify(self, value):
        if value is None:
            return "nil"
        if value is True:
            return "true"
        if value is False:
            return "false"
        if isinstance(value, float):
            s = str(value)
            if s.endswith(".0"):
                return s[:-2]
            return s
        return str(value)
