"""Dispatch base for LaTeXGenerator — defines the two singledispatch entry points.

The two module-level names ``expr_register`` and ``item_register`` expose the
``singledispatchmethod`` descriptors in a form that both mypy and pyright
understand.  Mixin files import these names and apply them as decorators:

    @expr_register.register(SomeNode)
    def _generate_some_node(self, node: SomeNode, parent: Expr | None = None) -> str:
        ...

The final ``LaTeXGenerator`` class inherits from ``CodegenDispatch`` plus all
the mixin classes so every registered handler is reachable through the MRO.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from functools import singledispatchmethod
from typing import TYPE_CHECKING, ClassVar, TypeVar, cast

from txt2tex.ast_nodes import (
    Abbreviation,
    AxDef,
    Binding,
    DocumentItem,
    Expr,
    FreeType,
    GenDef,
    HorizDef,
    Schema,
    SetComprehension,
    SyntaxBlock,
    Zed,
)

if TYPE_CHECKING:
    from txt2tex.ast_nodes import (
        BinaryOp,
        Identifier,
        Quantifier,
        SchemaInclusion,
    )
    from txt2tex.codegen.paragraphs import NoFuzzLintItem
    from txt2tex.codegen.projections import Projections

F = TypeVar("F", bound=Callable[..., object])


class RegisterHelper:
    """Typed stand-in for the singledispatchmethod descriptor.

    This class is never instantiated.  It exists only so that mypy and pyright
    understand that ``_expr_register.register(SomeType)`` is a typed decorator
    that preserves the decorated function's type.
    """

    def register(self, typ: type) -> Callable[[F], F]:  # type: ignore[empty-body]
        ...


class CodegenDispatch:
    """Base class carrying the two singledispatch entry points.

    All concrete handlers are registered against these two methods from the
    mixin classes in this package.  ``LaTeXGenerator`` inherits from both the
    mixin classes and ``_CodegenDispatch`` so every registered handler is
    reachable through the normal MRO.

    The ``TYPE_CHECKING`` block below declares cross-cutting state attributes
    and helper methods that live on ``LaTeXGenerator`` (or in mixins not yet
    extracted).  These declarations let mypy/pyright resolve ``self.X``
    references from mixin method bodies without any runtime effect — the
    actual implementations remain on ``LaTeXGenerator`` and are reached
    through the normal MRO.  As subsequent moves consolidate these helpers
    into their own mixin files, the declarations migrate out of here.
    """

    if TYPE_CHECKING:
        _in_z_paragraph: bool
        _in_inline_part: bool
        _binding_depth: int
        _warn_overflow: bool
        _overflow_warnings: list[str]
        _overflow_threshold: int
        _first_part_in_solution: bool
        _in_argue_block: bool
        _dollar_sanitise_registry: dict[str, str]
        _synth_abbrev_counter: int
        _in_hidden_fuzz_block: bool
        _projections: Projections
        _projection_display: bool
        nofuzz_lint_items: list[NoFuzzLintItem]
        _ra_tainted_names: set[str]
        _fuzz_declared_names: set[str]
        _toc_depth: int
        parts_format: str
        toc_parts: bool
        use_fuzz: bool
        BINARY_OPS: ClassVar[dict[str, str]]
        UNARY_OPS: ClassVar[dict[str, str]]
        QUANTIFIERS: ClassVar[dict[str, str]]
        _FUZZ_FUNCTION_LIKE_UNARY: ClassVar[frozenset[str]]

        def _has_line_breaks(self, expr: Expr) -> bool: ...
        def _generate_identifier(
            self, node: Identifier, parent: Expr | None = None
        ) -> str: ...
        def _check_overflow(
            self,
            latex: str,
            source_line: int,
            context: str,
            content_preview: str | None = None,
        ) -> None: ...
        def _expression_contains_ra_construct(self, expr: object) -> bool: ...
        def _expression_references_names(
            self, expr: object, names: frozenset[str]
        ) -> bool: ...
        def _is_ra_tainted(self, expr: Expr) -> bool: ...
        def _reject_ra_in_box(
            self, expr: Expr, line: int, rendered: str, block_kind: str | None
        ) -> None: ...
        def _collect_fuzz_declared_names(
            self, item: DocumentItem
        ) -> frozenset[str]: ...
        def _emit_schema_inclusion(
            self, incl: SchemaInclusion, block_kind: str | None
        ) -> str: ...
        def _get_indentation(self) -> str: ...
        def _get_bullet_separator(self) -> str: ...
        def _get_colon_separator(self) -> str: ...
        def _get_mid_separator(self) -> str: ...
        def _get_type_latex(self, name: str) -> str | None: ...
        def _get_closure_operator_latex(self, operator: str, operand: str) -> str: ...
        def _format_multiword_identifier(self, name: str) -> str: ...
        def _map_binary_operator(self, operator: str, base_latex: str) -> str: ...
        def _needs_parens(
            self, child: Expr, parent: BinaryOp, *, is_left_child: bool
        ) -> bool: ...
        def _quantifier_needs_parens(
            self, node: Quantifier, parent: Expr | None
        ) -> bool: ...
        def _escape_latex(self, text: str) -> str: ...
        def _escape_latex_text(self, text: str) -> str: ...
        def _process_paragraph_text(self, text: str, base_line: int = 1) -> str: ...
        def _convert_operators_to_latex(self, text: str) -> str: ...
        def _generate_document_items_with_consolidation(
            self, items: list[DocumentItem]
        ) -> list[str]: ...
        def _emit_attr_name(self, name: str) -> str: ...
        def _next_synth_name(self) -> str: ...
        def _binding_to_tuple_expr(self, binding: Binding) -> Expr: ...
        def _replace_binding_with_tuple(
            self, node: SetComprehension
        ) -> SetComprehension: ...
        def _emit_hidden_abbreviation(
            self, name_latex: str, expr: Expr
        ) -> list[str]: ...

    def generate_document_item(self, item: DocumentItem) -> list[str]:
        """Send only checked Z paragraphs through tuple selection resolution."""
        if isinstance(item, (AxDef, Schema, GenDef, Abbreviation, FreeType)):
            if item.nofuzz_reason is not None:
                return self._render_waiver(item)
            if isinstance(item, Abbreviation) and self._is_ra_tainted(item.expression):
                return self._render_item(item)
        elif not isinstance(item, (HorizDef, Zed, SyntaxBlock)):
            return self._render_item(item)
        environments: dict[type, str] = {
            AxDef: "axdef",
            Schema: "schema",
            GenDef: "gendef",
            SyntaxBlock: "syntax",
        }
        env = environments.get(type(item), "zed")
        return self._checked_paragraph(item, env, lambda: self._render_item(item))

    def _render_waiver(self, item: DocumentItem) -> list[str]:
        """Keep the visible waiver, but lint the equivalent projected body."""
        visible = self._render_item(item)
        projections = self._projections.waiver_probe(item)
        if projections.calls:
            # Retain the modifier during the second render: only fuzz should
            # judge unrelated waived constructs such as numeric powers.
            document, warn = self._projections, self._warn_overflow
            try:
                self._projections = projections
                self._warn_overflow = False
                self._render_item(item)
                lint = self.nofuzz_lint_items.pop()
            finally:
                self._projections, self._warn_overflow = document, warn
            snippet = "\n".join([*projections.definitions, lint.probe_snippet])
            self.nofuzz_lint_items[-1] = replace(lint, probe_snippet=snippet)
        return visible

    def _checked_paragraph(
        self, node: object, env: str, render: Callable[[], list[str]]
    ) -> list[str]:
        """Render both copies from the AST. Only the visible one reports overflow."""
        if not self.use_fuzz:
            return render()
        warn = self._warn_overflow
        try:
            self._projections.resolve(node)
            if not self._projections.calls:
                return render()
            self._warn_overflow = False
            checked = render()
            self._warn_overflow = warn
            self._projection_display = True
            visible = render()
        finally:
            self._warn_overflow = warn
            self._projection_display = False
            self._projections.calls.clear()
        # schemapk already provides an alias that preserves PK underlining.
        aliases = (
            []
            if env == "schema"
            else [
                rf"\let\projectionbox\{env}",
                rf"\let\endprojectionbox\end{env}",
            ]
        )
        return [
            r"\setbox0=\vbox{%",
            *self._projections.definitions,
            *checked,
            "}",
            *aliases,
            *visible,
        ]

    def _projection_env(self, env: str) -> str:
        return "projectionbox" if self._projection_display else env

    @singledispatchmethod
    def _render_item(self, item: DocumentItem) -> list[str]:
        """Generate LaTeX lines for a document item.

        Uses singledispatch to select the appropriate generator based on
        the item type. This fallback handles bare Expr nodes that appear
        as document items.

        Args:
            item: The document item node to generate. Can be Section,
                Solution, TruthTable, EquivChain, Schema, AxDef, or Expr.

        Returns:
            List of LaTeX lines (without newline characters).
        """
        # Fallback only reached for Expr types (all document types are registered)
        expr = cast("Expr", item)

        # Standalone set comprehension in fuzz mode: emit a hidden synthetic
        # abbreviation for fuzz validation before the visible inline-math copy.
        # Only emit when the converted expression is fuzz-safe: no remaining
        # RA construct (sigma, join, GROUP, ...) and no reference to a name
        # an earlier RA abbreviation defined (fuzz never saw it declared).
        if self.use_fuzz and isinstance(expr, SetComprehension):
            hidden_expr = self._replace_binding_with_tuple(expr)
            if not self._is_ra_tainted(hidden_expr):
                synth_name = self._next_synth_name()
                hidden_lines = self._emit_hidden_abbreviation(synth_name, hidden_expr)
                return hidden_lines + self._generate_expr_document_item(expr)

        return self._generate_expr_document_item(expr)

    def _generate_expr_document_item(self, expr: Expr) -> list[str]:
        """Emit the visible inline-math lines for an expression document item."""
        latex_expr = self.generate_expr(expr)

        if self._has_line_breaks(expr):
            lines: list[str] = []

            if self._in_inline_part:
                lines.append(r"\savedleftskip=\leftskip")
                lines.append(r"\noindent")
            else:
                lines.append(r"\noindent")

            lines.append(r"$\displaystyle")
            lines.append(r"\begin{array}{l}")
            lines.append(latex_expr)
            lines.append(r"\end{array}$")
            lines.append("")
            lines.append(r"\bigskip")
            lines.append("")
            return lines
        return [r"\noindent", f"${latex_expr}$", "", ""]

    @singledispatchmethod
    def generate_expr(self, expr: Expr, parent: Expr | None = None) -> str:
        """Generate LaTeX for expression (without wrapping in math mode).

        Uses singledispatch to select the appropriate generator based on
        the expression type. Each registered handler generates LaTeX for
        its specific node type, with precedence-aware parenthesization.

        Args:
            expr: The expression AST node to generate LaTeX for.
            parent: The parent expression context for precedence handling
                (None if top-level).

        Returns:
            LaTeX math-mode source code (caller wraps in $...$ or environments).

        Raises:
            TypeError: If expression type has no registered handler.
        """
        raise TypeError(f"Unknown expression type: {type(expr).__name__}")


# Expose the singledispatchmethod descriptors with a typed interface so that
# mypy and pyright understand @_expr_register.register(SomeNode) as a typed
# decorator.  The __dict__ access bypasses __get__ and returns the raw
# singledispatchmethod object, which mypy sees as Any; assigning it to a
# _RegisterHelper annotation makes the .register call fully typed.
expr_register: RegisterHelper = CodegenDispatch.__dict__["generate_expr"]
item_register: RegisterHelper = CodegenDispatch.__dict__["_render_item"]
