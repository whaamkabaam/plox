from plox.tokens import TokenType
from plox.ast_nodes import (
    Expr, Binary, Grouping, Literal, Unary, Variable, Assign, Logical, Call,
    Get, Set, This, Super, ListLiteral, IndexGet, IndexSet, Lambda,
    Stmt, Print, Expression, Var, VarDestructure, Block, If, While,
    Function, Return, Class,
)


class ConstantFolder:
    """small pass that folds literal-only arithmetic into a single Literal.

    runs between parse and resolve, never folds anything that touches
    a variable, a call, or a side-effecting expression.
    """

    def fold(self, statements):
        return [self._fold_stmt(s) for s in statements]

    def _fold_stmt(self, stmt):
        match stmt:
            case Print(expr):
                return Print(self._fold_expr(expr))
            case Expression(expr):
                return Expression(self._fold_expr(expr))
            case Var(name, init):
                return Var(name, None if init is None else self._fold_expr(init))
            case VarDestructure(names, init):
                return VarDestructure(names, self._fold_expr(init))
            case Block(statements):
                return Block([self._fold_stmt(s) for s in statements])
            case If(cond, then, else_):
                return If(
                    self._fold_expr(cond),
                    self._fold_stmt(then),
                    None if else_ is None else self._fold_stmt(else_),
                )
            case While(cond, body):
                return While(self._fold_expr(cond), self._fold_stmt(body))
            case Function(name, params, body):
                return Function(name, params, [self._fold_stmt(s) for s in body])
            case Return(kw, value):
                return Return(kw, None if value is None else self._fold_expr(value))
            case Class(name, superclass, methods):
                return Class(name, superclass, [self._fold_stmt(m) for m in methods])
            case _:
                return stmt

    def _fold_expr(self, expr):
        match expr:
            case Binary(left, op, right):
                left = self._fold_expr(left)
                right = self._fold_expr(right)
                if isinstance(left, Literal) and isinstance(right, Literal):
                    folded = self._try_binary(left.value, op, right.value)
                    if folded is not None:
                        return Literal(folded)
                return Binary(left, op, right)
            case Unary(op, right):
                right = self._fold_expr(right)
                if isinstance(right, Literal):
                    folded = self._try_unary(op, right.value)
                    if folded is not None:
                        return Literal(folded)
                return Unary(op, right)
            case Grouping(inner):
                inner = self._fold_expr(inner)
                if isinstance(inner, Literal):
                    return inner
                return Grouping(inner)
            case Logical(left, op, right):
                return Logical(self._fold_expr(left), op, self._fold_expr(right))
            case Call(callee, paren, args):
                return Call(self._fold_expr(callee), paren, [self._fold_expr(a) for a in args])
            case Assign(name, value):
                return Assign(name, self._fold_expr(value))
            case Get(obj, name):
                return Get(self._fold_expr(obj), name)
            case Set(obj, name, value):
                return Set(self._fold_expr(obj), name, self._fold_expr(value))
            case ListLiteral(bracket, elements):
                return ListLiteral(bracket, [self._fold_expr(e) for e in elements])
            case IndexGet(obj, bracket, index):
                return IndexGet(self._fold_expr(obj), bracket, self._fold_expr(index))
            case IndexSet(obj, bracket, index, value):
                return IndexSet(self._fold_expr(obj), bracket, self._fold_expr(index), self._fold_expr(value))
            case Lambda(params, body):
                return Lambda(params, [self._fold_stmt(s) for s in body])
            case _:
                return expr

    def _try_binary(self, lv, op, rv):
        t = op.type
        if t == TokenType.PLUS:
            if isinstance(lv, str) and isinstance(rv, str):
                return lv + rv
            if isinstance(lv, (int, float)) and isinstance(rv, (int, float)):
                return lv + rv
            return None
        if isinstance(lv, (int, float)) and isinstance(rv, (int, float)):
            if t == TokenType.MINUS:
                return lv - rv
            if t == TokenType.STAR:
                return lv * rv
            if t == TokenType.SLASH and rv != 0:
                return lv / rv
        return None

    def _try_unary(self, op, value):
        if op.type == TokenType.MINUS and isinstance(value, (int, float)):
            return -value
        if op.type == TokenType.BANG:
            if value is None or value is False:
                return True
            return False
        return None
