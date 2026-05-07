import time

from plox.tokens import Token, TokenType
from plox.ast_nodes import (
    Expr, Binary, Grouping, Literal, Unary, Variable, Assign, Logical, Call,
    Get, Set, This, Super, ListLiteral, IndexGet, IndexSet, Lambda,
    Stmt, Print, Expression, Var, VarDestructure, Block, If, While,
    Function, Return, Class,
)
from plox.environment import Environment
from plox.errors import LoxRuntimeError
from plox.builtins import (
    LoxList, ListNative, LenNative, PushNative, PopNative, GetNative,
    MapNative, FilterNative, ReduceNative,
)


def _stringify_value(value):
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


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class LoxFunction:
    def __init__(self, declaration, closure, is_initializer=False):
        self.declaration = declaration
        self.closure = closure
        self.is_initializer = is_initializer

    def bind(self, instance):
        env = Environment(self.closure)
        env.define("this", instance)
        return LoxFunction(self.declaration, env, self.is_initializer)

    def call(self, interpreter, arguments):
        env = Environment(self.closure)
        for i, param in enumerate(self.declaration.params):
            env.define(param.lexeme, arguments[i])
        try:
            interpreter._execute_block(self.declaration.body, env)
        except ReturnSignal as r:
            if self.is_initializer:
                return self.closure.get_at(0, "this")
            return r.value
        if self.is_initializer:
            return self.closure.get_at(0, "this")
        return None

    def arity(self):
        return len(self.declaration.params)

    def __str__(self):
        return f"<fn {self.declaration.name.lexeme}>"


class LoxClass:
    def __init__(self, name, superclass, methods):
        self.name = name
        self.superclass = superclass
        self.methods = methods

    def find_method(self, name):
        if name in self.methods:
            return self.methods[name]
        if self.superclass is not None:
            return self.superclass.find_method(name)
        return None

    def call(self, interpreter, arguments):
        instance = LoxInstance(self)
        initializer = self.find_method("init")
        if initializer is not None:
            initializer.bind(instance).call(interpreter, arguments)
        return instance

    def arity(self):
        initializer = self.find_method("init")
        if initializer is None:
            return 0
        return initializer.arity()

    def __str__(self):
        return self.name


class LoxInstance:
    def __init__(self, klass):
        self.klass = klass
        self.fields = {}

    def get(self, name):
        if name.lexeme in self.fields:
            return self.fields[name.lexeme]
        method = self.klass.find_method(name.lexeme)
        if method is not None:
            return method.bind(self)
        raise RuntimeError(f"undefined property '{name.lexeme}'")

    def set(self, name, value):
        self.fields[name.lexeme] = value

    def __str__(self):
        return f"{self.klass.name} instance"


class ClockNative:
    def call(self, interpreter, arguments):
        return time.time()

    def arity(self):
        return 0

    def __str__(self):
        return "<native fn clock>"


class TypeOfNative:
    def call(self, interpreter, arguments):
        x = arguments[0]
        if x is None:
            return "nil"
        if x is True or x is False:
            return "boolean"
        if isinstance(x, float):
            return "number"
        if isinstance(x, str):
            return "string"
        if isinstance(x, LoxList):
            return "list"
        if isinstance(x, LoxFunction):
            return "function"
        if isinstance(x, LoxClass):
            return "class"
        if isinstance(x, LoxInstance):
            return "instance"
        return "unknown"

    def arity(self):
        return 1

    def __str__(self):
        return "<native fn type_of>"


class ClassOfNative:
    def call(self, interpreter, arguments):
        x = arguments[0]
        if isinstance(x, LoxInstance):
            return x.klass
        return None

    def arity(self):
        return 1

    def __str__(self):
        return "<native fn class_of>"


class Interpreter:
    def __init__(self):
        self.globals = Environment()
        self.globals.define("clock", ClockNative())
        self.globals.define("type_of", TypeOfNative())
        self.globals.define("class_of", ClassOfNative())
        self.globals.define("list", ListNative())
        self.globals.define("len", LenNative())
        self.globals.define("push", PushNative())
        self.globals.define("pop", PopNative())
        self.globals.define("get", GetNative())
        self.globals.define("map", MapNative())
        self.globals.define("filter", FilterNative())
        self.globals.define("reduce", ReduceNative())
        self.environment = self.globals
        # id(expr) -> hop count, populated by the resolver
        self.locals = {}

    def resolve(self, expr, depth):
        self.locals[id(expr)] = depth

    def interpret(self, statements):
        for stmt in statements:
            self._execute(stmt)

    def _lookup_variable(self, name, expr):
        distance = self.locals.get(id(expr))
        if distance is not None:
            return self.environment.get_at(distance, name.lexeme)
        return self.globals.get(name.lexeme)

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
            case VarDestructure(names, initializer):
                value = self._evaluate(initializer)
                if not isinstance(value, LoxList):
                    raise RuntimeError("can only destructure a list")
                for i, n in enumerate(names):
                    if i >= len(value.elements):
                        raise RuntimeError(
                            f"destructuring mismatch: list has {len(value.elements)} elements, pattern wants {len(names)}"
                        )
                    self.environment.define(n.lexeme, value.elements[i])
            case Block(statements):
                self._execute_block(statements, Environment(self.environment))
            case Function(name, params, body):
                fn = LoxFunction(stmt, self.environment)
                self.environment.define(name.lexeme, fn)
            case Class(name, superclass_expr, method_decls):
                superclass_val = None
                if superclass_expr is not None:
                    superclass_val = self._evaluate(superclass_expr)
                    if not isinstance(superclass_val, LoxClass):
                        raise RuntimeError(f"superclass must be a class (line {name.line})")
                self.environment.define(name.lexeme, None)
                if superclass_val is not None:
                    self.environment = Environment(self.environment)
                    self.environment.define("super", superclass_val)
                methods = {}
                for m in method_decls:
                    is_init = m.name.lexeme == "init"
                    methods[m.name.lexeme] = LoxFunction(m, self.environment, is_init)
                klass = LoxClass(name.lexeme, superclass_val, methods)
                if superclass_val is not None:
                    self.environment = self.environment.parent
                self.environment.assign(name.lexeme, klass)
            case Return(keyword, value):
                v = None if value is None else self._evaluate(value)
                raise ReturnSignal(v)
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
                return self._lookup_variable(name, expr)
            case Assign(name, value_expr):
                v = self._evaluate(value_expr)
                distance = self.locals.get(id(expr))
                if distance is not None:
                    self.environment.assign_at(distance, name.lexeme, v)
                else:
                    self.globals.assign(name.lexeme, v)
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
            case Call(callee, paren, arguments):
                callee_val = self._evaluate(callee)
                args = [self._evaluate(a) for a in arguments]
                if not hasattr(callee_val, "call"):
                    raise LoxRuntimeError(paren, "can only call functions and classes")
                if len(args) != callee_val.arity():
                    raise LoxRuntimeError(paren, f"expected {callee_val.arity()} args, got {len(args)}")
                return callee_val.call(self, args)
            case Get(object_expr, name):
                obj = self._evaluate(object_expr)
                if not isinstance(obj, LoxInstance):
                    raise LoxRuntimeError(name, "only instances have properties")
                return obj.get(name)
            case Set(object_expr, name, value_expr):
                obj = self._evaluate(object_expr)
                if not isinstance(obj, LoxInstance):
                    raise LoxRuntimeError(name, "only instances have fields")
                v = self._evaluate(value_expr)
                obj.set(name, v)
                return v
            case This(keyword):
                return self._lookup_variable(keyword, expr)
            case Super(keyword, method):
                distance = self.locals[id(expr)]
                superclass_val = self.environment.get_at(distance, "super")
                # `this` is one scope deeper than `super`
                instance = self.environment.get_at(distance - 1, "this")
                method_fn = superclass_val.find_method(method.lexeme)
                if method_fn is None:
                    raise RuntimeError(f"undefined property '{method.lexeme}' (line {keyword.line})")
                return method_fn.bind(instance)
            case ListLiteral(_, elements):
                return LoxList([self._evaluate(e) for e in elements])
            case IndexGet(obj, bracket, index):
                obj_val = self._evaluate(obj)
                if not isinstance(obj_val, LoxList):
                    raise LoxRuntimeError(bracket, "can only index lists")
                idx = int(self._evaluate(index))
                if idx < 0 or idx >= len(obj_val.elements):
                    raise LoxRuntimeError(bracket, f"index {idx} out of range")
                return obj_val.elements[idx]
            case IndexSet(obj, bracket, index, value_expr):
                obj_val = self._evaluate(obj)
                if not isinstance(obj_val, LoxList):
                    raise LoxRuntimeError(bracket, "can only index lists")
                idx = int(self._evaluate(index))
                if idx < 0 or idx >= len(obj_val.elements):
                    raise LoxRuntimeError(bracket, f"index {idx} out of range")
                v = self._evaluate(value_expr)
                obj_val.elements[idx] = v
                return v
            case Lambda(params, body):
                # build a synthetic Function declaration so LoxFunction
                # can reuse its existing call machinery
                anon_name = Token(TokenType.IDENTIFIER, "<lambda>", None, 0)
                anon_decl = Function(anon_name, params, body)
                return LoxFunction(anon_decl, self.environment)
            case Grouping(inner):
                return self._evaluate(inner)
            case Unary(op, right):
                rv = self._evaluate(right)
                if op.type == TokenType.MINUS:
                    self._check_number_operand(op, rv)
                    return -rv
                if op.type == TokenType.BANG:
                    return not self._is_truthy(rv)
            case Binary(left, op, right):
                lv = self._evaluate(left)
                rv = self._evaluate(right)
                t = op.type
                if t == TokenType.PLUS:
                    if isinstance(lv, str) and isinstance(rv, str):
                        return lv + rv
                    if isinstance(lv, (int, float)) and isinstance(rv, (int, float)):
                        return lv + rv
                    raise LoxRuntimeError(op, "operands must be two numbers or two strings")
                if t == TokenType.MINUS:
                    self._check_number_operands(op, lv, rv)
                    return lv - rv
                if t == TokenType.STAR:
                    self._check_number_operands(op, lv, rv)
                    return lv * rv
                if t == TokenType.SLASH:
                    self._check_number_operands(op, lv, rv)
                    if rv == 0:
                        raise LoxRuntimeError(op, "division by zero")
                    return lv / rv
                if t == TokenType.GREATER:
                    self._check_number_operands(op, lv, rv)
                    return lv > rv
                if t == TokenType.GREATER_EQUAL:
                    self._check_number_operands(op, lv, rv)
                    return lv >= rv
                if t == TokenType.LESS:
                    self._check_number_operands(op, lv, rv)
                    return lv < rv
                if t == TokenType.LESS_EQUAL:
                    self._check_number_operands(op, lv, rv)
                    return lv <= rv
                if t == TokenType.EQUAL_EQUAL:
                    return self._is_equal(lv, rv)
                if t == TokenType.BANG_EQUAL:
                    return not self._is_equal(lv, rv)
        raise RuntimeError(f"unknown expression {expr}")

    def _execute_block(self, statements, environment):
        previous = self.environment
        self.environment = environment
        try:
            for stmt in statements:
                self._execute(stmt)
        finally:
            self.environment = previous

    def _check_number_operand(self, op, value):
        if isinstance(value, (int, float)):
            return
        raise LoxRuntimeError(op, "operand must be a number")

    def _check_number_operands(self, op, lv, rv):
        if isinstance(lv, (int, float)) and isinstance(rv, (int, float)):
            return
        raise LoxRuntimeError(op, "operands must be numbers")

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
        return _stringify_value(value)
