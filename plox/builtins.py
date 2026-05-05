class LoxList:
    def __init__(self, elements=None):
        self.elements = list(elements) if elements is not None else []

    def __str__(self):
        from plox.interpreter import _stringify_value
        return "[" + ", ".join(_stringify_value(e) for e in self.elements) + "]"


class ListNative:
    def call(self, interpreter, arguments):
        return LoxList()

    def arity(self):
        return 0

    def __str__(self):
        return "<native fn list>"


class LenNative:
    def call(self, interpreter, arguments):
        x = arguments[0]
        if isinstance(x, LoxList):
            return float(len(x.elements))
        if isinstance(x, str):
            return float(len(x))
        raise RuntimeError("len() expects a list or string")

    def arity(self):
        return 1

    def __str__(self):
        return "<native fn len>"


class PushNative:
    def call(self, interpreter, arguments):
        lst = arguments[0]
        if not isinstance(lst, LoxList):
            raise RuntimeError("push() expects a list")
        lst.elements.append(arguments[1])
        return None

    def arity(self):
        return 2

    def __str__(self):
        return "<native fn push>"


class PopNative:
    def call(self, interpreter, arguments):
        lst = arguments[0]
        if not isinstance(lst, LoxList):
            raise RuntimeError("pop() expects a list")
        if not lst.elements:
            raise RuntimeError("pop() on empty list")
        return lst.elements.pop()

    def arity(self):
        return 1

    def __str__(self):
        return "<native fn pop>"


class GetNative:
    def call(self, interpreter, arguments):
        lst = arguments[0]
        if not isinstance(lst, LoxList):
            raise RuntimeError("get() expects a list")
        idx = int(arguments[1])
        if idx < 0 or idx >= len(lst.elements):
            raise RuntimeError(f"index {idx} out of range")
        return lst.elements[idx]

    def arity(self):
        return 2

    def __str__(self):
        return "<native fn get>"


class MapNative:
    def call(self, interpreter, arguments):
        lst, fn = arguments
        if not isinstance(lst, LoxList):
            raise RuntimeError("map() expects a list")
        result = LoxList()
        for e in lst.elements:
            result.elements.append(fn.call(interpreter, [e]))
        return result

    def arity(self):
        return 2

    def __str__(self):
        return "<native fn map>"


class FilterNative:
    def call(self, interpreter, arguments):
        lst, fn = arguments
        if not isinstance(lst, LoxList):
            raise RuntimeError("filter() expects a list")
        result = LoxList()
        for e in lst.elements:
            if interpreter._is_truthy(fn.call(interpreter, [e])):
                result.elements.append(e)
        return result

    def arity(self):
        return 2

    def __str__(self):
        return "<native fn filter>"


class ReduceNative:
    def call(self, interpreter, arguments):
        lst, fn = arguments
        if not isinstance(lst, LoxList):
            raise RuntimeError("reduce() expects a list")
        if not lst.elements:
            raise RuntimeError("reduce() on empty list with no initial value")
        acc = lst.elements[0]
        for e in lst.elements[1:]:
            acc = fn.call(interpreter, [acc, e])
        return acc

    def arity(self):
        return 2

    def __str__(self):
        return "<native fn reduce>"
