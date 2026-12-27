"""A small template engine with the planted bugs repaired.

The real round uses the open-source Mako repository, which is not in this bank.
This file is a practice model of three parts of such an engine: the file lookup,
the lexer, and the visitor that turns a Python syntax tree back into source.
A template is compiled to Python source and executed, so only trusted people may
write templates.
"""
from __future__ import annotations

import ast
import html
import os
import posixpath
import re
from typing import Callable
from urllib.parse import quote_plus

MAX_INCLUDE_DEPTH = 50


class TemplateError(Exception):
    """Base class of every error that this engine raises on purpose."""


class TemplateSyntaxError(TemplateError):
    """The template text or an expression inside it is not valid."""


class TemplateNotFound(TemplateError):
    """No template file answers to the requested uri."""


_FILTERS: dict[str, Callable[[str], str]] = {
    "h": lambda text: html.escape(text, quote=True),
    "u": quote_plus,
    "trim": str.strip,
}

# ---------------------------------------------------------------- lexer: expressions

_CLOSER = {"(": ")", "[": "]", "{": "}"}


def _skip_string(text: str, start: int) -> int:
    """Return the index just past the string literal whose quote is at start."""
    quote = text[start]
    delimiter = quote * 3 if text.startswith(quote * 3, start) else quote
    i = start + len(delimiter)
    while i < len(text):
        if text[i] == "\\":
            i += 2  # the escaped character can never close the literal
        elif text.startswith(delimiter, i):
            return i + len(delimiter)
        elif text[i] == "\n" and len(delimiter) == 1:
            break
        else:
            i += 1
    raise TemplateSyntaxError("a string literal inside ${...} is not closed")


def scan_expression(text: str, start: int) -> tuple[str, list[str], int]:
    """Return (expression text, filter names, index just past the closing brace)."""
    if not 0 <= start <= len(text):
        raise ValueError("start must lie inside the text")
    awaited: list[str] = []  # closers that the open brackets still need
    i = start
    while i < len(text):
        char = text[i]
        if char in "'\"":
            i = _skip_string(text, i)
            continue
        if char == "#":  # a Python comment runs to the end of its line
            newline = text.find("\n", i)
            i = len(text) if newline < 0 else newline
            continue
        if char in _CLOSER:
            awaited.append(_CLOSER[char])
        elif awaited and char in ")]}":
            if char != awaited.pop():
                raise TemplateSyntaxError("the brackets inside ${...} do not match")
        elif char in ")]":
            raise TemplateSyntaxError("the brackets inside ${...} do not match")
        elif char == "}":
            return _checked(text[start:i]), [], i + 1
        elif char == "|" and not awaited:
            # Only a pipe outside every bracket starts the filter list.
            end = text.find("}", i)
            if end < 0:
                break
            names = [name.strip() for name in text[i + 1:end].split(",")]
            for name in names:
                if name not in _FILTERS:
                    raise TemplateSyntaxError(f"unknown filter {name!r}")
            return _checked(text[start:i]), names, end + 1
        i += 1
    raise TemplateSyntaxError("${ is not closed")


def _checked(expression: str) -> str:
    if not expression.strip():
        raise TemplateSyntaxError("${...} holds no expression")
    return expression.strip()


# ---------------------------------------------------------------- syntax tree to source

_BINARY = {
    ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.FloorDiv: "//",
    ast.Mod: "%", ast.Pow: "**", ast.MatMult: "@", ast.LShift: "<<", ast.RShift: ">>",
    ast.BitOr: "|", ast.BitAnd: "&", ast.BitXor: "^",
}
_UNARY = {ast.Not: "not ", ast.USub: "-", ast.UAdd: "+", ast.Invert: "~"}
_COMPARE = {
    ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=",
    ast.Is: "is", ast.IsNot: "is not", ast.In: "in", ast.NotIn: "not in",
}


class _SourceGenerator(ast.NodeVisitor):
    """Collect source text for one tree. Compound expressions get parentheses."""

    def __init__(self) -> None:
        self.parts: list[str] = []

    def write(self, text: str) -> None:
        self.parts.append(text)

    def generic_visit(self, node: ast.AST) -> None:
        # NodeVisitor would walk the children and write nothing for this node.
        # That silence turns a missing method into wrong output, so refuse instead.
        raise TemplateSyntaxError(f"unsupported Python syntax: {type(node).__name__}")

    def _comma_list(self, nodes: list[ast.expr]) -> None:
        for index, node in enumerate(nodes):
            if index:
                self.write(", ")
            self.visit(node)

    # Functions and their parameters.

    def visit_arg(self, node: ast.arg) -> None:
        self.write(node.arg)
        if node.annotation is not None:
            self.write(": ")
            self.visit(node.annotation)

    def visit_arguments(self, node: ast.arguments) -> None:
        first = True

        def comma() -> None:
            nonlocal first
            if not first:
                self.write(", ")
            first = False

        positional = node.posonlyargs + node.args
        padding = [None] * (len(positional) - len(node.defaults))
        for index, (arg, default) in enumerate(zip(positional, padding + node.defaults)):
            comma()
            self.visit(arg)
            if default is not None:
                self.write("=")
                self.visit(default)
            if index + 1 == len(node.posonlyargs):
                self.write(", /")
        if node.vararg is not None:
            comma()
            self.write("*")
            self.visit(node.vararg)
        elif node.kwonlyargs:
            comma()
            self.write("*")
        for arg, default in zip(node.kwonlyargs, node.kw_defaults):
            comma()
            self.visit(arg)
            if default is not None:
                self.write("=")
                self.visit(default)
        if node.kwarg is not None:
            comma()
            self.write("**")
            self.visit(node.kwarg)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self.write("(lambda ")
        self.visit(node.args)
        self.write(": ")
        self.visit(node.body)
        self.write(")")

    def visit_Call(self, node: ast.Call) -> None:
        self.visit(node.func)
        self.write("(")
        self._comma_list(node.args)
        for index, keyword in enumerate(node.keywords):
            if index or node.args:
                self.write(", ")
            self.write("**" if keyword.arg is None else keyword.arg + "=")
            self.visit(keyword.value)
        self.write(")")

    # Atoms and access.

    def visit_Name(self, node: ast.Name) -> None:
        self.write(node.id)

    def visit_Constant(self, node: ast.Constant) -> None:
        if node.value is Ellipsis:
            self.write("...")
        elif isinstance(node.value, (float, complex)):
            # repr gives "inf" for an overflowing literal, and that is only a name.
            self.write(repr(node.value).replace("inf", "1e309"))
        elif type(node.value) is int and node.value.bit_length() > 10_000:
            self.write(hex(node.value))  # Python refuses to write huge ints in decimal
        else:
            # The tree of u'x' differs from the tree of 'x', so the prefix stays.
            self.write((node.kind or "") + repr(node.value))

    def visit_Attribute(self, node: ast.Attribute) -> None:
        # "1.real" does not parse, so a literal base gets parentheses.
        literal = isinstance(node.value, ast.Constant)
        self.write("(" if literal else "")
        self.visit(node.value)
        self.write((")" if literal else "") + "." + node.attr)

    def visit_Subscript(self, node: ast.Subscript) -> None:
        self.visit(node.value)
        self.write("[")
        if isinstance(node.slice, ast.Tuple) and node.slice.elts:
            # A slice such as a[1:2, 3] may not stand inside parentheses.
            self._comma_list(node.slice.elts)
            self.write("," if len(node.slice.elts) == 1 else "")
        else:
            self.visit(node.slice)
        self.write("]")

    def visit_Slice(self, node: ast.Slice) -> None:
        if node.lower is not None:
            self.visit(node.lower)
        self.write(":")
        if node.upper is not None:
            self.visit(node.upper)
        if node.step is not None:
            self.write(":")
            self.visit(node.step)

    def visit_Starred(self, node: ast.Starred) -> None:
        self.write("*")
        self.visit(node.value)

    # Operators.

    def visit_BinOp(self, node: ast.BinOp) -> None:
        self.write("(")
        self.visit(node.left)
        self.write(f" {_BINARY[type(node.op)]} ")
        self.visit(node.right)
        self.write(")")

    def visit_UnaryOp(self, node: ast.UnaryOp) -> None:
        self.write("(" + _UNARY[type(node.op)])
        self.visit(node.operand)
        self.write(")")

    def visit_BoolOp(self, node: ast.BoolOp) -> None:
        word = " and " if isinstance(node.op, ast.And) else " or "
        self.write("(")
        for index, value in enumerate(node.values):
            self.write(word if index else "")
            self.visit(value)
        self.write(")")

    def visit_Compare(self, node: ast.Compare) -> None:
        self.write("(")
        self.visit(node.left)
        for operator, right in zip(node.ops, node.comparators):
            self.write(f" {_COMPARE[type(operator)]} ")
            self.visit(right)
        self.write(")")

    def visit_IfExp(self, node: ast.IfExp) -> None:
        self.write("(")
        self.visit(node.body)
        self.write(" if ")
        self.visit(node.test)
        self.write(" else ")
        self.visit(node.orelse)
        self.write(")")

    # Displays and comprehensions.

    def visit_Tuple(self, node: ast.Tuple) -> None:
        self.write("(")
        self._comma_list(node.elts)
        self.write(",)" if len(node.elts) == 1 else ")")

    def visit_List(self, node: ast.List) -> None:
        self.write("[")
        self._comma_list(node.elts)
        self.write("]")

    def visit_Set(self, node: ast.Set) -> None:
        self.write("{")
        self._comma_list(node.elts)
        self.write("}")

    def visit_Dict(self, node: ast.Dict) -> None:
        self.write("{")
        for index, (key, value) in enumerate(zip(node.keys, node.values)):
            self.write(", " if index else "")
            if key is None:
                self.write("**")
            else:
                self.visit(key)
                self.write(": ")
            self.visit(value)
        self.write("}")

    def _comprehension(self, opener: str, element: ast.expr,
                       generators: list[ast.comprehension], closer: str) -> None:
        self.write(opener)
        self.visit(element)
        for generator in generators:
            self.visit(generator)
        self.write(closer)

    def visit_ListComp(self, node: ast.ListComp) -> None:
        self._comprehension("[", node.elt, node.generators, "]")

    def visit_SetComp(self, node: ast.SetComp) -> None:
        self._comprehension("{", node.elt, node.generators, "}")

    def visit_GeneratorExp(self, node: ast.GeneratorExp) -> None:
        self._comprehension("(", node.elt, node.generators, ")")

    def visit_DictComp(self, node: ast.DictComp) -> None:
        self.write("{")
        self.visit(node.key)
        self.write(": ")
        self._comprehension("", node.value, node.generators, "}")

    def visit_comprehension(self, node: ast.comprehension) -> None:
        if node.is_async:
            raise TemplateSyntaxError("unsupported Python syntax: async comprehension")
        self.write(" for ")
        self.visit(node.target)
        self.write(" in ")
        self.visit(node.iter)
        for condition in node.ifs:
            self.write(" if ")
            self.visit(condition)


_PARSE_ERRORS = (SyntaxError, ValueError, RecursionError, MemoryError)


def _generate(node: ast.AST) -> str:
    generator = _SourceGenerator()
    try:
        generator.visit(node)
    except RecursionError:
        raise TemplateSyntaxError("the expression is nested too deeply") from None
    return "".join(generator.parts)


def _compiled(source: str, mode: str) -> None:
    """Raise TemplateSyntaxError unless Python accepts the generated source."""
    try:
        compile(source, "<template>", mode)
    except _PARSE_ERRORS as error:
        raise TemplateSyntaxError(f"Python rejects {source[:60]!r}: {error}") from None


def expression_source(code: str) -> str:
    """Return Python source that parses to the same syntax tree as the expression code."""
    try:
        tree = ast.parse(code.strip(), mode="eval")
    except _PARSE_ERRORS as error:
        raise TemplateSyntaxError(f"bad expression {code[:60]!r}: {error}") from None
    source = _generate(tree.body)
    _compiled(source, "eval")
    return source


def signature_source(signature: str) -> str:
    """Return a signature such as name(a, b=1), rebuilt from its syntax tree."""
    try:
        body = ast.parse(f"def {signature}: pass").body
    except _PARSE_ERRORS as error:
        raise TemplateSyntaxError(f"bad signature {signature[:60]!r}: {error}") from None
    function = body[0]
    if (len(body) != 1 or not isinstance(function, ast.FunctionDef)
            or function.returns is not None or getattr(function, "type_params", None)
            or len(function.body) != 1 or not isinstance(function.body[0], ast.Pass)):
        raise TemplateSyntaxError(f"bad signature {signature[:60]!r}")
    source = f"{function.name}({_generate(function.args)})"
    _compiled(f"def {source}: pass", "exec")
    return source


# ---------------------------------------------------------------- template compiler

_COMMENT_LINE = re.compile(r"[ \t]*##[^\n]*\n?")
_ESCAPED_PERCENT = re.compile(r"([ \t]*)%%")
_CONTROL_LINE = re.compile(r"[ \t]*%([^\n]*)\n?")
_SPECIAL = re.compile(r"\$\{|</?%|\n")
_DEF_OPEN = re.compile(r'<%def\s+name="([^"]*)"\s*>')
_DEF_CLOSE = re.compile(r"</%def\s*>")
_INCLUDE = re.compile(r'<%include\s+file="([^"]*)"\s*/>')


def _refuse_reserved(names: list[str]) -> None:
    """The generated module keeps its own names behind two underscores."""
    for name in names:
        if name.startswith("__"):
            raise TemplateSyntaxError(f"{name!r} is reserved, because it starts with __")


class _Compiler:
    """Translate template text into the source of one Python module."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0
        self.line = 1
        self.counted = 0
        self.defs: list[str] = []
        self.main: list[str] = ["__out = []"]
        self.lines = self.main
        # Each open block is [keyword, line number, whether else was seen].
        self.blocks: list[list] = []

    def emit(self, code: str) -> None:
        self.lines.append("    " * len(self.blocks) + code)

    def line_number(self) -> int:
        # Count only the text since the last call, so many calls stay linear in total.
        self.line += self.text.count("\n", self.counted, self.pos)
        self.counted = self.pos
        return self.line

    def compile(self) -> str:
        try:
            while self.pos < len(self.text):
                self._step()
        except TemplateSyntaxError as error:
            raise TemplateSyntaxError(f"line {self.line_number()}: {error}") from None
        if self.blocks:
            keyword, line, _ = self.blocks[-1]
            raise TemplateSyntaxError(f"line {line}: {keyword} is never closed")
        return "\n".join(self.defs + self.main) + "\n"

    def _step(self) -> None:
        text, start = self.text, self.pos
        if start == 0 or text[start - 1] == "\n":
            comment = _COMMENT_LINE.match(text, start)
            if comment:
                self.pos = comment.end()
                return
            escaped = _ESCAPED_PERCENT.match(text, start)
            if escaped:
                self._text(escaped.group(1) + "%")
                self.pos = escaped.end()
                return
            control = _CONTROL_LINE.match(text, start)
            if control:
                self._control(control.group(1).strip())
                self.pos = control.end()
                return
        if text.startswith("${", start):
            expression, filters, end = scan_expression(text, start + 2)
            code = f"__str({expression_source(expression)})"
            for name in filters:
                code = f"__filters[{name!r}]({code})"
            self.emit(f"__out.append({code})")
            self.pos = end
        elif text.startswith(("<%", "</%"), start):
            self._tag()
        else:
            special = _SPECIAL.search(text, start)
            end = len(text) if special is None else special.start()
            if special is not None and special.group() == "\n":
                end += 1
            self._text(text[start:end])
            self.pos = end

    def _text(self, text: str) -> None:
        self.emit(f"__out.append({text!r})")

    def _tag(self) -> None:
        opened = _DEF_OPEN.match(self.text, self.pos)
        closed = _DEF_CLOSE.match(self.text, self.pos)
        include = _INCLUDE.match(self.text, self.pos)
        if opened:
            if self.blocks:
                raise TemplateSyntaxError("a def must stand at the top level")
            signature = signature_source(opened.group(1))
            function = ast.parse(f"def {opened.group(1)}: pass").body[0]
            _refuse_reserved([function.name])
            _refuse_reserved([n.arg for n in ast.walk(function) if isinstance(n, ast.arg)])
            self.lines = self.defs
            self.emit(f"def {signature}:")
            self.blocks.append(["def", self.line_number(), False])
            self.emit("__out = []")
        elif closed:
            if not self.blocks or self.blocks[-1][0] != "def":
                raise TemplateSyntaxError("</%def> does not match an open def")
            self.emit('return "".join(__out)')
            self.blocks.pop()
            self.lines = self.main
        elif include:
            self.emit(f"__out.append(__include({include.group(1)!r}))")
        else:
            raise TemplateSyntaxError("unsupported tag")
        self.pos = (opened or closed or include).end()

    def _control(self, line: str) -> None:
        ending = re.fullmatch(r"end(if|for)\s*(#.*)?", line)
        if ending:
            if not self.blocks or self.blocks[-1][0] != ending.group(1):
                raise TemplateSyntaxError(f"end{ending.group(1)} does not match an open block")
            self.blocks.pop()
            return
        if re.match(r"(elif\b|else\s*:)", line):
            if not self.blocks or self.blocks[-1][0] != "if" or self.blocks[-1][2]:
                raise TemplateSyntaxError("elif or else does not match an open if")
            block = self.blocks.pop()
            if line.startswith("elif"):
                self.emit(f"elif {self._header(line[2:], ast.If)}:")
            elif re.fullmatch(r"else\s*:\s*(#.*)?", line):
                self.emit("else:")
                block[2] = True
            else:
                raise TemplateSyntaxError(f"bad control line {line!r}")
            self.blocks.append(block)
        elif re.match(r"if\b", line):
            self.emit(f"if {self._header(line, ast.If)}:")
            self.blocks.append(["if", self.line_number(), False])
        elif re.match(r"for\b", line):
            self.emit(f"for {self._header(line, ast.For)}:")
            self.blocks.append(["for", self.line_number(), False])
        else:
            raise TemplateSyntaxError(f"bad control line {line!r}")
        self.emit("pass")  # keeps an empty block legal

    @staticmethod
    def _header(line: str, kind: type) -> str:
        """Return the header of an if or a for, without its keyword and its colon."""
        try:
            body = ast.parse(line + "\n    pass").body
        except _PARSE_ERRORS as error:
            raise TemplateSyntaxError(f"bad control line {line!r}: {error}") from None
        node = body[0]
        if len(body) != 1 or not isinstance(node, kind):
            raise TemplateSyntaxError(f"bad control line {line!r}")
        if isinstance(node, ast.For):
            _refuse_reserved([n.id for n in ast.walk(node.target) if isinstance(n, ast.Name)])
            return f"{_generate(node.target)} in {_generate(node.iter)}"
        return _generate(node.test)


class Template:
    """A compiled template."""

    def __init__(self, text: str, lookup: TemplateLookup | None = None) -> None:
        self._lookup = lookup
        source = _Compiler(text).compile()
        try:
            self._code = compile(source, "<template>", "exec")
        except _PARSE_ERRORS as error:
            raise TemplateSyntaxError(f"Python rejects the template: {error}") from None

    def render(self, /, **context: object) -> str:
        """Return the text of the template for these context names."""
        for name in context:
            if name.startswith("__"):
                raise ValueError("a context name may not start with __")
        return self._render(context, 0)

    def _render(self, context: dict[str, object], depth: int) -> str:
        if depth > MAX_INCLUDE_DEPTH:
            raise TemplateError(f"includes are nested more than {MAX_INCLUDE_DEPTH} deep")

        def include(uri: str) -> str:
            if self._lookup is None:
                raise TemplateNotFound(f"{uri!r}: this template has no lookup")
            return self._lookup.get_template(uri)._render(context, depth + 1)

        # A fresh namespace per render keeps two renders from sharing state.
        namespace = {**context, "__str": str, "__filters": _FILTERS, "__include": include}
        exec(self._code, namespace)
        return "".join(namespace["__out"])


# ---------------------------------------------------------------- file lookup


class TemplateLookup:
    """Find templates by uri in an ordered list of directories."""

    def __init__(self, directories: list[str]) -> None:
        self.directories = [os.fspath(directory) for directory in directories]

    def resolve(self, uri: str) -> str:
        """Return the path of the first file that answers to uri."""
        relative = posixpath.normpath(uri.lstrip("/"))
        if relative == ".." or relative.startswith("../"):
            raise TemplateNotFound(f"{uri!r} leaves the template directories")
        for directory in self.directories:
            path = os.path.join(directory, relative)
            # A directory of the same name also "exists", so ask for a file.
            if os.path.isfile(path):
                return path
        raise TemplateNotFound(f"{uri!r} is in none of {self.directories}")

    def get_template(self, uri: str) -> Template:
        """Return the compiled template that answers to uri."""
        with open(self.resolve(uri), encoding="utf-8") as handle:
            return Template(handle.read(), lookup=self)
