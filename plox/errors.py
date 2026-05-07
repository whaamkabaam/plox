class LoxRuntimeError(RuntimeError):
    """raised when a Lox program does something illegal at runtime.

    distinguishes user-program errors from bugs in the interpreter itself.
    carries the offending token so callers can report a line number.
    """

    def __init__(self, token, message):
        line = token.line if token is not None else "?"
        super().__init__(f"{message} (line {line})")
        self.token = token
        self.message = message
