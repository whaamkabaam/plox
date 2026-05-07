from plox.tokens import Token, TokenType
from plox.ast_nodes import (
    Expr, Binary, Grouping, Literal, Unary, Variable, Assign, Logical, Call,
    Get, Set, This, Super, ListLiteral, IndexGet, IndexSet, Lambda,
    Stmt, Print, Expression, Var, VarDestructure, Block, If, While,
    Function, Return, Class,
)


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.current = 0

    def parse(self):
        statements = []
        while not self._is_at_end():
            statements.append(self._declaration())
        return statements

    def _declaration(self):
        if self._match(TokenType.CLASS):
            return self._class_declaration()
        # only consume FUN as a named-function declaration if a NAME follows.
        # `fun (...)` falls through to be parsed as a lambda expression.
        if self._check(TokenType.FUN) and self._check_next(TokenType.IDENTIFIER):
            self._advance()
            return self._function("function")
        if self._match(TokenType.VAR):
            return self._var_declaration()
        return self._statement()

    def _check_next(self, type):
        if self.current + 1 >= len(self.tokens):
            return False
        return self.tokens[self.current + 1].type == type

    def _class_declaration(self):
        name = self._consume(TokenType.IDENTIFIER, "expect class name")
        superclass = None
        if self._match(TokenType.LESS):
            super_name = self._consume(TokenType.IDENTIFIER, "expect superclass name")
            superclass = Variable(super_name)
        self._consume(TokenType.LEFT_BRACE, "expect '{' before class body")
        methods = []
        while not self._check(TokenType.RIGHT_BRACE) and not self._is_at_end():
            methods.append(self._function("method"))
        self._consume(TokenType.RIGHT_BRACE, "expect '}' after class body")
        return Class(name, superclass, methods)

    def _function(self, kind):
        name = self._consume(TokenType.IDENTIFIER, f"expect {kind} name")
        self._consume(TokenType.LEFT_PAREN, f"expect '(' after {kind} name")
        params = []
        if not self._check(TokenType.RIGHT_PAREN):
            params.append(self._consume(TokenType.IDENTIFIER, "expect parameter name"))
            while self._match(TokenType.COMMA):
                params.append(self._consume(TokenType.IDENTIFIER, "expect parameter name"))
        self._consume(TokenType.RIGHT_PAREN, "expect ')' after parameters")
        self._consume(TokenType.LEFT_BRACE, f"expect '{{' before {kind} body")
        body = self._block()
        return Function(name, params, body)

    def _var_declaration(self):
        if self._match(TokenType.LEFT_BRACKET):
            # destructuring: var [a, b, c] = expr;
            names = []
            if not self._check(TokenType.RIGHT_BRACKET):
                names.append(self._consume(TokenType.IDENTIFIER, "expect variable name"))
                while self._match(TokenType.COMMA):
                    names.append(self._consume(TokenType.IDENTIFIER, "expect variable name"))
            self._consume(TokenType.RIGHT_BRACKET, "expect ']' in destructuring pattern")
            self._consume(TokenType.EQUAL, "destructuring requires an initializer")
            initializer = self._expression()
            self._consume(TokenType.SEMICOLON, "expect ';' after var declaration")
            return VarDestructure(names, initializer)
        name = self._consume(TokenType.IDENTIFIER, "expect variable name")
        initializer = None
        if self._match(TokenType.EQUAL):
            initializer = self._expression()
        self._consume(TokenType.SEMICOLON, "expect ';' after var declaration")
        return Var(name, initializer)

    def _statement(self):
        if self._match(TokenType.FOR):
            return self._for_statement()
        if self._match(TokenType.IF):
            return self._if_statement()
        if self._match(TokenType.WHILE):
            return self._while_statement()
        if self._match(TokenType.PRINT):
            return self._print_statement()
        if self._match(TokenType.RETURN):
            return self._return_statement()
        if self._match(TokenType.LEFT_BRACE):
            return Block(self._block())
        return self._expression_statement()

    def _return_statement(self):
        keyword = self._previous()
        value = None
        if not self._check(TokenType.SEMICOLON):
            value = self._expression()
        self._consume(TokenType.SEMICOLON, "expect ';' after return value")
        return Return(keyword, value)

    def _for_statement(self):
        self._consume(TokenType.LEFT_PAREN, "expect '(' after for")

        if self._match(TokenType.SEMICOLON):
            initializer = None
        elif self._match(TokenType.VAR):
            initializer = self._var_declaration()
        else:
            initializer = self._expression_statement()

        condition = None
        if not self._check(TokenType.SEMICOLON):
            condition = self._expression()
        self._consume(TokenType.SEMICOLON, "expect ';' after for condition")

        increment = None
        if not self._check(TokenType.RIGHT_PAREN):
            increment = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "expect ')' after for clauses")

        body = self._statement()

        # desugar: increment runs at end of each loop body
        if increment is not None:
            body = Block([body, Expression(increment)])
        # desugar: missing condition is true (infinite loop until break, but we don't have break)
        if condition is None:
            condition = Literal(True)
        body = While(condition, body)
        # desugar: initializer runs once before the loop, in an outer scope
        if initializer is not None:
            body = Block([initializer, body])

        return body

    def _if_statement(self):
        self._consume(TokenType.LEFT_PAREN, "expect '(' after if")
        condition = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "expect ')' after if condition")
        then_branch = self._statement()
        else_branch = None
        if self._match(TokenType.ELSE):
            else_branch = self._statement()
        return If(condition, then_branch, else_branch)

    def _while_statement(self):
        self._consume(TokenType.LEFT_PAREN, "expect '(' after while")
        condition = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "expect ')' after while condition")
        body = self._statement()
        return While(condition, body)

    def _block(self):
        statements = []
        while not self._check(TokenType.RIGHT_BRACE) and not self._is_at_end():
            statements.append(self._declaration())
        self._consume(TokenType.RIGHT_BRACE, "expect '}' after block")
        return statements

    def _print_statement(self):
        value = self._expression()
        self._consume(TokenType.SEMICOLON, "expect ';' after value")
        return Print(value)

    def _expression_statement(self):
        expr = self._expression()
        self._consume(TokenType.SEMICOLON, "expect ';' after expression")
        return Expression(expr)

    def _expression(self):
        return self._assignment()

    def _assignment(self):
        expr = self._or()
        if self._match(TokenType.EQUAL):
            equals = self._previous()
            value = self._assignment()
            if isinstance(expr, Variable):
                return Assign(expr.name, value)
            if isinstance(expr, Get):
                return Set(expr.object, expr.name, value)
            if isinstance(expr, IndexGet):
                return IndexSet(expr.object, expr.bracket, expr.index, value)
            raise RuntimeError(f"invalid assignment target at line {equals.line}")
        return expr

    def _or(self):
        expr = self._and()
        while self._match(TokenType.OR):
            op = self._previous()
            right = self._and()
            expr = Logical(expr, op, right)
        return expr

    def _and(self):
        expr = self._equality()
        while self._match(TokenType.AND):
            op = self._previous()
            right = self._equality()
            expr = Logical(expr, op, right)
        return expr

    def _equality(self):
        expr = self._comparison()
        while self._match(TokenType.BANG_EQUAL, TokenType.EQUAL_EQUAL):
            op = self._previous()
            right = self._comparison()
            expr = Binary(expr, op, right)
        return expr

    def _comparison(self):
        expr = self._term()
        while self._match(TokenType.GREATER, TokenType.GREATER_EQUAL,
                          TokenType.LESS, TokenType.LESS_EQUAL):
            op = self._previous()
            right = self._term()
            expr = Binary(expr, op, right)
        return expr

    def _term(self):
        expr = self._factor()
        while self._match(TokenType.MINUS, TokenType.PLUS):
            op = self._previous()
            right = self._factor()
            expr = Binary(expr, op, right)
        return expr

    def _factor(self):
        expr = self._unary()
        while self._match(TokenType.SLASH, TokenType.STAR):
            op = self._previous()
            right = self._unary()
            expr = Binary(expr, op, right)
        return expr

    def _unary(self):
        if self._match(TokenType.BANG, TokenType.MINUS):
            op = self._previous()
            right = self._unary()
            return Unary(op, right)
        return self._call()

    def _call(self):
        expr = self._primary()
        while True:
            if self._match(TokenType.LEFT_PAREN):
                arguments = []
                if not self._check(TokenType.RIGHT_PAREN):
                    arguments.append(self._expression())
                    while self._match(TokenType.COMMA):
                        arguments.append(self._expression())
                paren = self._consume(TokenType.RIGHT_PAREN, "expect ')' after arguments")
                expr = Call(expr, paren, arguments)
            elif self._match(TokenType.DOT):
                name = self._consume(TokenType.IDENTIFIER, "expect property name after '.'")
                expr = Get(expr, name)
            elif self._match(TokenType.LEFT_BRACKET):
                bracket = self._previous()
                index = self._expression()
                self._consume(TokenType.RIGHT_BRACKET, "expect ']' after index")
                expr = IndexGet(expr, bracket, index)
            else:
                break
        return expr

    def _primary(self):
        if self._match(TokenType.FALSE):
            return Literal(False)
        if self._match(TokenType.TRUE):
            return Literal(True)
        if self._match(TokenType.NIL):
            return Literal(None)
        if self._match(TokenType.NUMBER, TokenType.STRING):
            return Literal(self._previous().literal)
        if self._match(TokenType.THIS):
            return This(self._previous())
        if self._match(TokenType.SUPER):
            keyword = self._previous()
            self._consume(TokenType.DOT, "expect '.' after 'super'")
            method = self._consume(TokenType.IDENTIFIER, "expect superclass method name")
            return Super(keyword, method)
        if self._match(TokenType.IDENTIFIER):
            return Variable(self._previous())
        if self._match(TokenType.LEFT_PAREN):
            expr = self._expression()
            self._consume(TokenType.RIGHT_PAREN, "expect ')' after expression")
            return Grouping(expr)
        if self._match(TokenType.LEFT_BRACKET):
            bracket = self._previous()
            elements = []
            if not self._check(TokenType.RIGHT_BRACKET):
                elements.append(self._expression())
                while self._match(TokenType.COMMA):
                    elements.append(self._expression())
            self._consume(TokenType.RIGHT_BRACKET, "expect ']' after list elements")
            return ListLiteral(bracket, elements)
        if self._match(TokenType.FUN):
            self._consume(TokenType.LEFT_PAREN, "expect '(' after 'fun' for lambda")
            params = []
            if not self._check(TokenType.RIGHT_PAREN):
                params.append(self._consume(TokenType.IDENTIFIER, "expect parameter name"))
                while self._match(TokenType.COMMA):
                    params.append(self._consume(TokenType.IDENTIFIER, "expect parameter name"))
            self._consume(TokenType.RIGHT_PAREN, "expect ')' after parameters")
            self._consume(TokenType.LEFT_BRACE, "expect '{' before lambda body")
            body = self._block()
            return Lambda(params, body)
        raise RuntimeError(f"expect expression, got {self._peek()}")

    def _match(self, *types):
        for t in types:
            if self._check(t):
                self._advance()
                return True
        return False

    def _check(self, type):
        if self._is_at_end():
            return False
        return self._peek().type == type

    def _advance(self):
        if not self._is_at_end():
            self.current += 1
        return self._previous()

    def _is_at_end(self):
        return self._peek().type == TokenType.EOF

    def _peek(self):
        return self.tokens[self.current]

    def _previous(self):
        return self.tokens[self.current - 1]

    def _consume(self, type, message):
        if self._check(type):
            return self._advance()
        raise RuntimeError(f"{message}: got {self._peek()}")
