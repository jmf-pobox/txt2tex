"""Resolve numeric tuple selections in the lexical scope of a checked paragraph."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, fields
from typing import cast

from txt2tex.ast_nodes import (
    Abbreviation,
    ASTNode,
    AxDef,
    BinaryOp,
    Declaration,
    FunctionApp,
    FunctionType,
    GenDef,
    GenericInstantiation,
    HorizDef,
    Identifier,
    Lambda,
    Quantifier,
    Schema,
    SchemaInclusion,
    SchemaText,
    SetComprehension,
    Tuple,
    TupleProjection,
)


class NumericProjectionError(ValueError):
    """A checked selection has no proven tuple arity or is out of bounds."""


@dataclass(frozen=True)
class _Shape:
    """Only the structure needed for selection; fuzz still checks the types."""

    parts: tuple[_Shape, ...] = ()
    element: _Shape | None = None
    result: _Shape | None = None
    attributes: tuple[tuple[str, _Shape], ...] = ()


_UNKNOWN = _Shape()
_Scope = dict[str, _Shape]
_DIGITS = (
    "Zero",
    "One",
    "Two",
    "Three",
    "Four",
    "Five",
    "Six",
    "Seven",
    "Eight",
    "Nine",
)


def _letters(n: int) -> str:
    return "".join(_DIGITS[int(d)] for d in str(n))


def _children(node: object) -> Iterator[object]:
    if isinstance(node, ASTNode):
        for field in fields(node):
            yield getattr(node, field.name)
    elif isinstance(node, (list, tuple)):
        yield from cast("list[object] | tuple[object, ...]", node)


def _names(node: object) -> Iterator[str]:
    if isinstance(node, str):
        yield node
    for child in _children(node):
        yield from _names(child)


def _factors(node: BinaryOp) -> Iterator[object]:
    # Parentheses around a factor make that product ONE component. An alias
    # is also a single factor, even when it denotes a product.
    for child in (node.left, node.right):
        if (
            isinstance(child, BinaryOp)
            and child.operator == "cross"
            and not child.explicit_parens
        ):
            yield from _factors(child)
        else:
            yield child


class Projections:
    """Document declarations and fresh helpers, reset for every REPL input."""

    def __init__(self, items: object) -> None:
        self._names = set(_names(items))
        self._globals: _Scope = {}
        self._helpers: dict[tuple[int, int], str] = {}
        self._waiver = False
        self.definitions: list[str] = []
        self.calls: dict[int, str] = {}

    def waiver_probe(self, node: object) -> Projections:
        """Use prior declarations, but give each isolated probe its own helpers."""
        probe = Projections(node)
        probe._globals = self._globals.copy()
        probe._waiver = True
        probe.resolve(node)
        return probe

    def resolve(self, node: object) -> None:
        """Collect calls by node identity, keeping source order across boxes."""
        self.definitions.clear()
        self.calls.clear()
        self._visit(node, self._globals)

    def _selector(self, arity: int, index: int, scope: _Scope) -> str:
        if arity == 2:
            toolkit = ("first", "second")[index - 1]
            if toolkit not in scope:
                return toolkit
        key = arity, index
        if key not in self._helpers:
            name = f"pick{_letters(arity)}{_letters(index)}"
            while name in self._names:
                name += "X"
            self._names.add(name)
            self._helpers[key] = name
            variables = [chr(97 + i % 26) * (1 + i // 26) for i in range(arity)]
            types = ",".join(v.upper() for v in variables)
            decls = "; ".join(f"{v}:{v.upper()}" for v in variables)
            self.definitions.extend(
                [
                    r"\begin{zed}",
                    rf"{name}[{types}] == (\lambda {decls} @ {variables[index - 1]})",
                    r"\end{zed}",
                ]
            )
        return self._helpers[key]

    def _selection(self, node: TupleProjection, scope: _Scope) -> _Shape:
        base = self._visit(node.base, scope)
        index = node.index
        if isinstance(index, str):
            return dict(base.attributes).get(index, _UNKNOWN)
        arity = len(base.parts)
        prefix = f"line {node.line}: tuple projection .{index}"
        if not arity:
            # Leave untranslatable selections for fuzz, but keep checking the
            # rest of the waiver for known out-of-range positions.
            if self._waiver:
                return _UNKNOWN
            raise NumericProjectionError(
                f"{prefix}: cannot infer tuple arity. Declare the base with an "
                "explicit product such as 'p : A cross B', or use a named "
                "projection function."
            )
        if not 1 <= index <= arity:
            raise NumericProjectionError(
                f"{prefix} is outside arity {arity}. Use a position from 1 to {arity}."
            )
        self.calls[id(node)] = self._selector(arity, index, scope)
        return base.parts[index - 1]

    def _domain(self, node: object, scope: _Scope) -> _Shape:
        return self._visit(node, scope).element or _UNKNOWN

    def _box(self, node: AxDef | GenDef | Schema | SchemaText, scope: _Scope) -> _Shape:
        local = scope.copy()
        if not isinstance(node, SchemaText):
            local.update(dict.fromkeys(node.generic_params or [], _UNKNOWN))
        declared: _Scope = {}
        for decl in node.declarations:
            if isinstance(decl, Declaration):
                names = {decl.variable: self._domain(decl.type_expr, local)}
            else:
                names = self._inclusion(decl, local)
            declared.update(names)
            local.update(names)
        self._visit(node.predicates, local)
        if isinstance(node, (AxDef, GenDef)):
            scope.update(declared)
        shape = _Shape(element=_Shape(attributes=tuple(declared.items())))
        if isinstance(node, Schema) and node.name:
            scope[node.name] = shape
        return shape

    def _inclusion(self, node: SchemaInclusion, scope: _Scope) -> _Scope:
        self._visit(node.generics, scope)
        name = node.name.rstrip("'")
        fields = (scope.get(name, _UNKNOWN).element or _UNKNOWN).attributes
        suffix = node.name[len(name) :]
        result = {k + suffix: v for k, v in fields}
        if node.decoration:
            result.update({k + suffix + "'": v for k, v in fields})
        return result

    def _binder(
        self, node: Quantifier | Lambda | SetComprehension, scope: _Scope
    ) -> _Shape:
        domain = self._domain(node.domain, scope)
        local = {**scope, **dict.fromkeys(node.variables, domain)}
        if isinstance(node, SetComprehension):
            for name, expr in node.extra_declarations or []:
                local[name] = self._domain(expr, local)
            self._visit(node.predicate, local)
            return _Shape(element=self._visit(node.expression, local))
        if isinstance(node, Lambda):
            return _Shape(result=self._visit(node.body, local))
        if node.tuple_pattern:
            # (x,y) : A cross B binds x : A and y : B, unlike x,y : A cross B.
            if len(node.variables) == len(domain.parts):
                local.update(zip(node.variables, domain.parts, strict=True))
            else:
                local.update(dict.fromkeys(node.variables, _UNKNOWN))
        if node.schema_binding:
            binding = node.schema_binding
            inclusion = SchemaInclusion(
                line=binding.line,
                column=binding.column,
                name=binding.schema_name,
                decoration=(
                    binding.decoration
                    if binding.decoration in ("Delta", "Xi")
                    else None
                ),
            )
            local.update(self._inclusion(inclusion, scope))
        self._visit(node.body, local)
        self._visit(node.expression, local)
        return _UNKNOWN

    def _visit(self, node: object, scope: _Scope) -> _Shape:
        if isinstance(node, Identifier):
            return scope.get(node.name, _UNKNOWN)
        if isinstance(node, TupleProjection):
            return self._selection(node, scope)
        if isinstance(node, Tuple):
            return _Shape(parts=tuple(self._visit(e, scope) for e in node.elements))
        if isinstance(node, BinaryOp) and node.operator == "cross":
            parts = tuple(self._domain(e, scope) for e in _factors(node))
            return _Shape(element=_Shape(parts=parts))
        if isinstance(node, FunctionType):
            self._visit(node.domain, scope)
            return _Shape(element=_Shape(result=self._domain(node.range, scope)))
        if isinstance(node, FunctionApp):
            self._visit(node.args, scope)
            return self._visit(node.function, scope).result or _UNKNOWN
        if isinstance(node, GenericInstantiation):
            self._visit(node.type_params, scope)
            return self._visit(node.base, scope)
        if isinstance(node, (Quantifier, Lambda, SetComprehension)):
            return self._binder(node, scope)
        if isinstance(node, (AxDef, GenDef, Schema, SchemaText)):
            return self._box(node, scope)
        if isinstance(node, Abbreviation):
            local = {**scope, **dict.fromkeys(node.generic_params or [], _UNKNOWN)}
            scope[node.name] = self._visit(node.expression, local)
        elif isinstance(node, HorizDef):
            local = {**scope, **dict.fromkeys(node.generics or [], _UNKNOWN)}
            scope[node.name] = self._visit(node.body, local)
        else:
            for child in _children(node):
                self._visit(child, scope)
        return _UNKNOWN
