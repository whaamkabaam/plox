from plox.tokens import Token, TokenType
from plox.ast_nodes import Expr, Binary, Grouping, Literal, Unary


class Interpreter:
    def interpret(self, expr):
        return self._evaluate(expr)

    def _evaluate(self, expr):
        match expr:
            case Literal(value):
                return value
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
        return bool(value)

    def _is_equal(self, a, b):
        return a == b
