"""Tests for relational algebra operators (Phase 2.2).

Covers the five AST nodes (Restrict, Project, RelationRename, NaturalJoin, Divide),
their token types, parser cases, and LaTeX generator output.  Negative cases
use the three-assertion pattern: message, line, column.

Acceptance probes at the end verify the canonical rendering for
relational algebra expressions.
"""

from __future__ import annotations

import pytest

from txt2tex.ast_nodes import (
    Abbreviation,
    BinaryOp,
    Divide,
    Document,
    DocumentItem,
    Expr,
    Identifier,
    NaturalJoin,
    Project,
    RelationRename,
    Restrict,
)
from txt2tex.latex_gen import LaTeXGenerator
from txt2tex.lexer import Lexer
from txt2tex.parser import Parser, ParserError
from txt2tex.tokens import Token, TokenType

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _lex(src: str) -> list[Token]:
    """Tokenize src."""
    return Lexer(src).tokenize()


def _parse(src: str) -> Document:
    """Parse src into a Document, wrapping bare Expr results in a Document."""
    result = Parser(_lex(src)).parse()
    if isinstance(result, Document):
        return result
    # Bare expression returned by parse() in single-expression mode
    return Document(items=[result], line=1, column=1)


def _expr(src: str) -> DocumentItem:
    """Parse a single-line algebra expression and return the first document item."""
    return _parse(src).items[0]


def _expr_latex(src: str) -> str:
    """Generate LaTeX for an expression (math content without wrapper)."""
    gen = LaTeXGenerator(use_fuzz=True)
    ast = Parser(_lex(src)).parse()
    item: Expr = ast.items[0] if isinstance(ast, Document) else ast  # type: ignore[assignment]
    return gen.generate_expr(item)


# ---------------------------------------------------------------------------
# Lexer: token types for new keywords
# ---------------------------------------------------------------------------


class TestAlgebraLexer:
    """New token types tokenize correctly."""

    def test_sigma_token(self) -> None:
        """'sigma' lexes to SIGMA token."""
        tokens = _lex("sigma")
        assert tokens[0].type == TokenType.SIGMA
        assert tokens[0].value == "sigma"

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("<sigma[(x>1](R)>", [TokenType.GREATER_THAN, TokenType.RANGLE]),
            (
                "<sigma[count(sigma[(x>1](R))>2](S)>",
                [TokenType.GREATER_THAN, TokenType.GREATER_THAN, TokenType.RANGLE],
            ),
        ],
    )
    def test_sigma_releases_delimiters_at_closing_bracket(
        self, text: str, expected: list[TokenType]
    ) -> None:
        assert [token.type for token in _lex(text) if token.value == ">"] == expected

    def test_mismatched_closer_still_ends_sigma_scope(self) -> None:
        angles = [t.type for t in _lex("<sigma[(x<1](R)>") if t.value in {"<", ">"}]
        assert angles == [TokenType.LANGLE, TokenType.LESS_THAN, TokenType.RANGLE]

    def test_pi_token(self) -> None:
        """'pi' lexes to PI token."""
        tokens = _lex("pi")
        assert tokens[0].type == TokenType.PI
        assert tokens[0].value == "pi"

    def test_rho_is_identifier(self) -> None:
        """'rho' is no longer reserved — lexes as IDENTIFIER."""
        tokens = _lex("rho")
        assert tokens[0].type == TokenType.IDENTIFIER
        assert tokens[0].value == "rho"

    def test_join_token(self) -> None:
        """'join' lexes to JOIN token."""
        tokens = _lex("join")
        assert tokens[0].type == TokenType.JOIN
        assert tokens[0].value == "join"

    def test_div_token(self) -> None:
        """'div' lexes to DIV token."""
        tokens = _lex("div")
        assert tokens[0].type == TokenType.DIV
        assert tokens[0].value == "div"


# ---------------------------------------------------------------------------
# Parser — Restrict (sigma)
# ---------------------------------------------------------------------------


class TestRestrictParser:
    """Parser produces Restrict nodes for sigma[pred](R)."""

    def test_restrict_simple(self) -> None:
        """sigma[p](R) produces Restrict with predicate and relation."""
        node = _expr("sigma[p](R)")
        assert isinstance(node, Restrict)
        assert isinstance(node.predicate, Identifier)
        assert node.predicate.name == "p"
        assert isinstance(node.relation, Identifier)
        assert node.relation.name == "R"

    def test_restrict_comparison_predicate(self) -> None:
        """sigma[rating >= 4](Artist) — predicate is BinaryOp."""
        node = _expr("sigma[rating >= 4](Artist)")
        assert isinstance(node, Restrict)
        assert isinstance(node.predicate, BinaryOp)
        assert node.predicate.operator == ">="

    def test_restrict_position(self) -> None:
        """Restrict node carries start position of sigma keyword."""
        node = _expr("sigma[p](R)")
        assert node.line == 1
        assert node.column == 1

    def test_restrict_nested_relation(self) -> None:
        """sigma can wrap another algebra expression as relation."""
        node = _expr("sigma[p](sigma[q](R))")
        assert isinstance(node, Restrict)
        assert isinstance(node.relation, Restrict)

    def test_restrict_without_parens(self) -> None:
        """sigma[p]R (no parentheses) produces Restrict."""
        node = _expr("sigma[p]R")
        assert isinstance(node, Restrict)
        assert isinstance(node.predicate, Identifier)
        assert node.predicate.name == "p"
        assert isinstance(node.relation, Identifier)
        assert node.relation.name == "R"

    def test_restrict_without_parens_comparison(self) -> None:
        """sigma[rating >= 4]Artist — paren-free with comparison predicate."""
        node = _expr("sigma[rating >= 4]Artist")
        assert isinstance(node, Restrict)
        assert isinstance(node.predicate, BinaryOp)
        assert node.predicate.operator == ">="
        assert isinstance(node.relation, Identifier)
        assert node.relation.name == "Artist"

    def test_restrict_without_parens_nested(self) -> None:
        """sigma[p]sigma[q](R) — paren-free sigma wrapping parenthesised sigma."""
        node = _expr("sigma[p]sigma[q](R)")
        assert isinstance(node, Restrict)
        assert isinstance(node.relation, Restrict)


# ---------------------------------------------------------------------------
# Parser — Project (pi)
# ---------------------------------------------------------------------------


class TestProjectParser:
    """Parser produces Project nodes for pi[A, B](R)."""

    def test_project_single_attr(self) -> None:
        """pi[a](R) produces Project with one attribute."""
        node = _expr("pi[a](R)")
        assert isinstance(node, Project)
        assert node.attrs == ["a"]

    def test_project_multiple_attrs(self) -> None:
        """pi[genre, label](Artist) produces Project with two attributes."""
        node = _expr("pi[genre, label](Artist)")
        assert isinstance(node, Project)
        assert node.attrs == ["genre", "label"]

    def test_project_position(self) -> None:
        """Project node carries start position of pi keyword."""
        node = _expr("pi[a](R)")
        assert node.line == 1
        assert node.column == 1

    def test_project_relation_is_identifier(self) -> None:
        """Project relation is an Identifier."""
        node = _expr("pi[a](R)")
        assert isinstance(node, Project)
        assert isinstance(node.relation, Identifier)
        assert node.relation.name == "R"

    def test_project_without_parens(self) -> None:
        """pi[a,b]R (no parentheses) produces Project."""
        node = _expr("pi[a,b]R")
        assert isinstance(node, Project)
        assert node.attrs == ["a", "b"]
        assert isinstance(node.relation, Identifier)
        assert node.relation.name == "R"

    def test_project_without_parens_single_attr(self) -> None:
        """pi[a]R — paren-free with single attribute."""
        node = _expr("pi[a]R")
        assert isinstance(node, Project)
        assert node.attrs == ["a"]
        assert isinstance(node.relation, Identifier)
        assert node.relation.name == "R"


# ---------------------------------------------------------------------------
# Parser — RelationRename
# ---------------------------------------------------------------------------


class TestRelationRenameParser:
    """Parser produces RelationRename nodes for R[new/old] in relational context."""

    def test_rename_single_pair_in_pi(self) -> None:
        """R[b/a] inside pi[...](R[b/a]) produces RelationRename with one pair."""
        node = _expr("pi[b](R[b/a])")
        assert isinstance(node, Project)
        assert isinstance(node.relation, RelationRename)
        assert node.relation.pairs == [("b", "a")]
        assert isinstance(node.relation.relation, Identifier)
        assert node.relation.relation.name == "R"

    def test_rename_multiple_pairs_in_pi(self) -> None:
        """R[b/a, d/c] inside pi produces RelationRename with two pairs."""
        node = _expr("pi[b, d](R[b/a, d/c])")
        assert isinstance(node, Project)
        assert isinstance(node.relation, RelationRename)
        assert node.relation.pairs == [("b", "a"), ("d", "c")]

    def test_rename_in_sigma(self) -> None:
        """R[b/a] inside sigma[p](R[b/a]) produces RelationRename."""
        node = _expr("sigma[b != 0](R[b/a])")
        assert isinstance(node, Restrict)
        assert isinstance(node.relation, RelationRename)
        assert node.relation.pairs == [("b", "a")]

    def test_rename_right_of_join(self) -> None:
        """R[b/a] as right operand of join produces RelationRename."""
        # The right operand of join is parsed in relational context
        node = _expr("pi[b](S join R[b/a])")
        assert isinstance(node, Project)
        inner = node.relation
        assert isinstance(inner, NaturalJoin)
        assert isinstance(inner.right, RelationRename)
        assert inner.right.pairs == [("b", "a")]

    def test_rename_on_parenthesised_join(self) -> None:
        """(S join T)[a/x] — rename on a parenthesised compound expression."""
        node = _expr("(S join T)[a/x]")
        assert isinstance(node, RelationRename)
        assert node.pairs == [("a", "x")]
        assert isinstance(node.relation, NaturalJoin)

    def test_rename_on_sigma_result(self) -> None:
        """sigma[p](R)[a/x] — rename on the result of a sigma."""
        node = _expr("sigma[p](R)[a/x]")
        assert isinstance(node, RelationRename)
        assert node.pairs == [("a", "x")]
        assert isinstance(node.relation, Restrict)

    def test_rename_on_pi_result(self) -> None:
        """pi[a,b](R)[c/a] — rename on the result of a pi."""
        node = _expr("pi[a,b](R)[c/a]")
        assert isinstance(node, RelationRename)
        assert node.pairs == [("c", "a")]
        assert isinstance(node.relation, Project)

    def test_rename_position(self) -> None:
        """RelationRename node carries position of opening bracket."""
        node = _expr("pi[b](R[b/a])")
        assert isinstance(node, Project)
        inner = node.relation
        assert isinstance(inner, RelationRename)
        assert inner.line >= 1
        assert inner.column >= 1

    def test_compound_base_rename(self) -> None:
        """(pi[x](R))[b/a] — compound base produces RelationRename."""
        node = _expr("pi[b](pi[x](R)[b/a])")
        assert isinstance(node, Project)
        inner = node.relation
        assert isinstance(inner, RelationRename)
        assert inner.pairs == [("b", "a")]
        assert isinstance(inner.relation, Project)

    def test_rename_pair_direction(self) -> None:
        """RelationRename pairs[0] is the new name, pairs[1] is the old name."""
        node = _expr("pi[album](Album[album/name])")
        assert isinstance(node, Project)
        inner = node.relation
        assert isinstance(inner, RelationRename)
        assert inner.pairs[0] == ("album", "name")  # new, old per Z RM §3.11

    def test_top_level_abbreviation_routes_to_relation_rename(self) -> None:
        """`B == R[a/b]` at top level — RHS routes via _in_relational_context."""
        ast = _parse("B == R[new/old]")
        item = ast.items[0]
        assert isinstance(item, Abbreviation)
        assert isinstance(item.expression, RelationRename)
        assert item.expression.pairs == [("new", "old")]

    def test_top_level_abbreviation_rename_emits_inline_math(self) -> None:
        """`B == R[a/b]` emits via `\\noindent $...$`, not inside a Z paragraph.

        Regression for the engine routing bug: SchemaRename inside `\\begin{zed}`
        contains an unescaped `/`, which fuzz rejects.  RelationRename routes
        through inline math (fuzz skips inline math content).
        """
        src = "TITLE: probe\n\ngiven Foo\nschema R\n  a : Foo\nend\n\nB == R[new/old]\n"
        ast_result = Parser(Lexer(src).tokenize()).parse()
        assert isinstance(ast_result, Document)
        latex = LaTeXGenerator().generate_document(ast_result)
        assert "\\noindent" in latex
        assert "$B == R[new/old]$" in latex
        # The abbreviation must NOT be inside a Z paragraph.
        assert "\\begin{zed}\nB ==" not in latex

    def test_plain_abbreviation_still_emits_in_zed(self) -> None:
        """Plain `A == B` without a relational construct stays in `\\begin{zed}`.

        Pins that the `_in_relational_context=True` set in `_parse_abbreviation`
        does NOT silently shove every abbreviation into inline math — only
        ones whose RHS the DAT-expression detector flags as relational.
        """
        src = "TITLE: probe\n\ngiven Foo\n\nThing == Foo\n"
        ast_result = Parser(Lexer(src).tokenize()).parse()
        assert isinstance(ast_result, Document)
        latex = LaTeXGenerator().generate_document(ast_result)
        # The abbreviation MUST be inside a Z paragraph (begin{zed}).
        assert "\\begin{zed}" in latex
        # And NOT routed to inline math.
        assert "$Thing == Foo$" not in latex


# ---------------------------------------------------------------------------
# Parser — NaturalJoin (join)
# ---------------------------------------------------------------------------


class TestNaturalJoinParser:
    """Parser produces NaturalJoin nodes for R join S and R join [p] S."""

    def test_natural_join_no_subscript(self) -> None:
        """R join S → NaturalJoin with subscript=None."""
        node = _expr("R join S")
        assert isinstance(node, NaturalJoin)
        assert isinstance(node.left, Identifier)
        assert node.left.name == "R"
        assert isinstance(node.right, Identifier)
        assert node.right.name == "S"
        assert node.subscript is None

    def test_theta_join(self) -> None:
        """R join [p] S → NaturalJoin with subscript=p."""
        node = _expr("R join [p] S")
        assert isinstance(node, NaturalJoin)
        assert node.subscript is not None
        assert isinstance(node.subscript, Identifier)
        assert node.subscript.name == "p"

    def test_theta_join_equality_predicate(self) -> None:
        """R join [x = y] S → subscript is BinaryOp(=)."""
        node = _expr("R join [x = y] S")
        assert isinstance(node, NaturalJoin)
        assert isinstance(node.subscript, BinaryOp)
        assert node.subscript.operator == "="

    def test_natural_join_position(self) -> None:
        """NaturalJoin node carries position of join operator."""
        node = _expr("R join S")
        assert node.line == 1


# ---------------------------------------------------------------------------
# Parser — Divide (div)
# ---------------------------------------------------------------------------


class TestDivideParser:
    """Parser produces Divide nodes for R div S."""

    def test_divide_simple(self) -> None:
        """R div S → Divide with left=R, right=S."""
        node = _expr("R div S")
        assert isinstance(node, Divide)
        assert isinstance(node.left, Identifier)
        assert node.left.name == "R"
        assert isinstance(node.right, Identifier)
        assert node.right.name == "S"

    def test_divide_position(self) -> None:
        """Divide node carries position of div operator."""
        node = _expr("R div S")
        assert node.line == 1


# ---------------------------------------------------------------------------
# Parser — Composition and nesting
# ---------------------------------------------------------------------------


class TestAlgebraComposition:
    """Algebra operators compose and nest correctly."""

    def test_nested_sigma_in_pi(self) -> None:
        """pi[a](sigma[p](R)) — project of restrict."""
        node = _expr("pi[a](sigma[p](R))")
        assert isinstance(node, Project)
        assert isinstance(node.relation, Restrict)

    def test_nested_rename_in_sigma_in_pi(self) -> None:
        """pi[b](sigma[b=0](R[b/a])) — rename inside sigma inside pi."""
        node = _expr("pi[b](sigma[b = 0](R[b/a]))")
        assert isinstance(node, Project)
        assert isinstance(node.relation, Restrict)
        assert isinstance(node.relation.relation, RelationRename)

    def test_algebra_with_set_union(self) -> None:
        """pi[a](R union S) — project of union."""
        node = _expr("pi[a](R union S)")
        assert isinstance(node, Project)
        assert isinstance(node.relation, BinaryOp)
        assert node.relation.operator == "union"

    def test_algebra_with_set_difference(self) -> None:
        """pi[a](R - S) — project of set difference."""
        node = _expr("pi[a](R - S)")
        assert isinstance(node, Project)
        assert isinstance(node.relation, BinaryOp)
        assert node.relation.operator == "-"


# ---------------------------------------------------------------------------
# Generator — Restrict
# ---------------------------------------------------------------------------


class TestRestrictGenerator:
    r"""LaTeX generator emits \mathrm{Restrict}_{pred}(rel) for Restrict nodes."""

    def test_restrict_simple(self) -> None:
        r"""sigma[p](R) → \mathrm{Restrict}_{p}(R)."""
        result = _expr_latex("sigma[p](R)")
        assert result == r"\mathrm{Restrict}_{p}(R)"

    def test_restrict_comparison(self) -> None:
        r"""sigma[rating >= 4](R) → \mathrm{Restrict}_{rating \geq 4}(R)."""
        result = _expr_latex("sigma[rating >= 4](R)")
        assert r"\mathrm{Restrict}_{" in result
        assert r"\geq" in result
        assert r"4" in result

    @pytest.mark.parametrize(
        ("source", "expected"),
        [
            ("sigma[#<1>>0](R)", r"\mathrm{Restrict}_{\# \langle 1 \rangle > 0}(R)"),
            (
                "sigma[f(<<(x>1)>, <>>)>0](R)",
                (
                    r"\mathrm{Restrict}_{f(\langle \langle (x > 1) \rangle,"
                    r" \langle \rangle \rangle) > 0}(R)"
                ),
            ),
            (
                "sigma [f([[a]])>0 land #⟨1⟩>0](R)",
                (
                    r"\mathrm{Restrict}_{f(\lbag a \rbag) > 0"
                    r" \land \# \langle 1 \rangle > 0}(R)"
                ),
            ),
            (
                "sigma[count(sigma[x>1](R))>2](S)",
                r"\mathrm{Restrict}_{count(\mathrm{Restrict}_{x > 1}(R)) > 2}(S)",
            ),
            ("sigma[price<10](Item)", r"\mathrm{Restrict}_{price < 10}(Item)"),
            (
                "sigma[(x<1) land y>2](R)",
                r"\mathrm{Restrict}_{(x < 1) \land y > 2}(R)",
            ),
            (
                "sigma[{x : N | x<1} = s](R)",
                r"\mathrm{Restrict}_{\{~ x : \nat | x < 1 ~\} = s}(R)",
            ),
            (
                "sigma[<(x<1)> = s](R)",
                r"\mathrm{Restrict}_{\langle (x < 1) \rangle = s}(R)",
            ),
            ("sigma[#<1><2](R)", r"\mathrm{Restrict}_{\# \langle 1 \rangle < 2}(R)"),
            ("sigma[x<<1>](R)", r"\mathrm{Restrict}_{x < \langle 1 \rangle}(R)"),
            ("sigma[f x](R)", r"\mathrm{Restrict}_{f(x)}(R)"),
            ("sigma[f <>](R)", r"\mathrm{Restrict}_{f(\langle \rangle)}(R)"),
            (
                "sigma[f <<1>, <>>](R)",
                (
                    r"\mathrm{Restrict}_{f(\langle \langle 1 \rangle,"
                    r" \langle \rangle \rangle)}(R)"
                ),
            ),
            ("sigma[f⟨1⟩>0](R)", r"\mathrm{Restrict}_{f(\langle 1 \rangle) > 0}(R)"),
            ("sigma[f <1>>0](R)", r"\mathrm{Restrict}_{f(\langle 1 \rangle) > 0}(R)"),
            ("sigma[f(<1>)>0](R)", r"\mathrm{Restrict}_{f(\langle 1 \rangle) > 0}(R)"),
            ("sigma[R~<S](T)", r"\mathrm{Restrict}_{R \inv < S}(T)"),
            ("sigma[R+<S](T)", r"\mathrm{Restrict}_{R \plus < S}(T)"),
            ("sigma[R*<S](T)", r"\mathrm{Restrict}_{R \star < S}(T)"),
            ("sigma[R+ <1>](T)", r"\mathrm{Restrict}_{R \plus(\langle 1 \rangle)}(T)"),
            ("sigma[R* <1>](T)", r"\mathrm{Restrict}_{R \star(\langle 1 \rangle)}(T)"),
            (
                "sigma[x < 10 land y>2](R)",
                r"\mathrm{Restrict}_{x < 10 \land y > 2}(R)",
            ),
        ],
    )
    def test_restrict_unspaced_comparison(self, source: str, expected: str) -> None:
        assert _expr_latex(source) == expected

    @pytest.mark.parametrize(
        ("compact", "spaced", "expected"),
        [
            ("x<1 land y>2", "x < 1 land y > 2", r"x < 1 \land y > 2"),
            (
                "x<1 land y>2 land z<3",
                "x < 1 land y > 2 land z < 3",
                r"x < 1 \land y > 2 \land z < 3",
            ),
            (
                "count(sigma[x<1 land y>2](R))<3",
                "count(sigma[x < 1 land y > 2](R)) < 3",
                r"count(\mathrm{Restrict}_{x < 1 \land y > 2}(R)) < 3",
            ),
        ],
    )
    def test_sigma_comparison_spacing(
        self, compact: str, spaced: str, expected: str
    ) -> None:
        for predicate in (compact, spaced):
            assert _expr_latex(f"sigma[{predicate}](R)") == (
                rf"\mathrm{{Restrict}}_{{{expected}}}(R)"
            )

    def test_restrict_with_named_relation(self) -> None:
        r"""sigma[p](Artist) → \mathrm{Restrict}_{p}(Artist) (no relvar wrapping)."""
        result = _expr_latex("sigma[p](Artist)")
        assert result == r"\mathrm{Restrict}_{p}(Artist)"

    def test_restrict_rating_attribute_italic(self) -> None:
        r"""sigma[rating >= 4](Artist) — rating and Artist both render italic."""
        result = _expr_latex("sigma[rating >= 4](Artist)")
        assert r"\mathrm{rating}" not in result
        assert r"\mathrm{Artist}" not in result
        assert "Artist" in result

    def test_restrict_without_parens_same_output(self) -> None:
        r"""sigma[p]R renders identically to sigma[p](R)."""
        assert _expr_latex("sigma[p]R") == _expr_latex("sigma[p](R)")


# ---------------------------------------------------------------------------
# Generator — Project
# ---------------------------------------------------------------------------


class TestProjectGenerator:
    r"""LaTeX generator emits \mathrm{Project}_{attrs}(rel) for Project nodes."""

    def test_project_subscript_form(self) -> None:
        r"""pi[a](R) emits subscript form, never the legacy brace form."""
        result = _expr_latex("pi[a](R)")
        assert r"\mathrm{Project}_{a}(R)" in result
        # Pin: the legacy brace form must never appear in current output.
        assert r"\mathrm{Project}\{" not in result

    def test_project_single_attr(self) -> None:
        r"""pi[a](R) → \mathrm{Project}_{a}(R)."""
        result = _expr_latex("pi[a](R)")
        assert result == r"\mathrm{Project}_{a}(R)"

    def test_project_multiple_attrs(self) -> None:
        r"""pi[genre, label](R) → \mathrm{Project}_{genre, label}(R)."""
        result = _expr_latex("pi[genre, label](R)")
        assert result == r"\mathrm{Project}_{genre, label}(R)"

    def test_project_named_relation(self) -> None:
        r"""pi[genre, label](Artist) → \mathrm{Project}_{genre, label}(Artist)."""
        result = _expr_latex("pi[genre, label](Artist)")
        assert result == r"\mathrm{Project}_{genre, label}(Artist)"

    def test_project_attr_in_subscript(self) -> None:
        r"""pi[Artist](R) — Artist in subscript."""
        result = _expr_latex("pi[Artist](R)")
        assert result == r"\mathrm{Project}_{Artist}(R)"

    def test_project_without_parens_same_output(self) -> None:
        r"""pi[a,b]R renders identically to pi[a,b](R)."""
        assert _expr_latex("pi[a,b]R") == _expr_latex("pi[a,b](R)")


# ---------------------------------------------------------------------------
# Generator — RelationRename
# ---------------------------------------------------------------------------


class TestRelationRenameGenerator:
    """LaTeX generator emits R[new/old] pass-through for RelationRename nodes."""

    def test_rename_single_pair(self) -> None:
        """pi[b](R[b/a]) → R[b/a] literal emit (no mathrm)."""
        result = _expr_latex("pi[b](R[b/a])")
        assert "R[b/a]" in result
        assert r"\mathrm{Rename}" not in result

    def test_rename_multiple_pairs(self) -> None:
        """pi[b, d](R[b/a, d/c]) → R[b/a, d/c] literal emit."""
        result = _expr_latex("pi[b, d](R[b/a, d/c])")
        assert "R[b/a, d/c]" in result

    def test_rename_named_relation(self) -> None:
        """pi[album](Album[album/name]) → Album[album/name] literal emit."""
        result = _expr_latex("pi[album](Album[album/name])")
        assert "Album[album/name]" in result
        assert r"\mathrm{Rename}" not in result

    def test_rename_no_mathrm(self) -> None:
        """RelationRename never emits mathrm anywhere."""
        result = _expr_latex("pi[b](R[b/a])")
        assert r"\mathrm{Rename}" not in result
        assert r"\mathrm{rename}" not in result

    def test_compound_base_rename_emit(self) -> None:
        """(pi[x](R))[b/a] emits with parentheses around compound base."""
        result = _expr_latex("pi[b]((pi[x](R))[b/a])")
        assert "[b/a]" in result
        # Compound base is wrapped in parens
        assert "(" in result


# ---------------------------------------------------------------------------
# Generator — NaturalJoin
# ---------------------------------------------------------------------------


class TestNaturalJoinGenerator:
    r"""LaTeX generator: \mathrm{Join}(R, S) for both natural join and theta-join.

    Natural join (no subscript) emits \mathrm{Join}(R, S).
    Theta-join emits \mathrm{Join}_{p}(R, S).
    """

    def test_natural_join(self) -> None:
        r"""R join S → \mathrm{Join}(R, S)."""
        result = _expr_latex("R join S")
        assert result == r"\mathrm{Join}(R, S)"

    def test_theta_join(self) -> None:
        r"""R join [p] S → \mathrm{Join}_{p}(R, S) (function form)."""
        result = _expr_latex("R join [p] S")
        assert result == r"\mathrm{Join}_{p}(R, S)"

    def test_natural_join_named_relations(self) -> None:
        r"""Album join Track → \mathrm{Join}(Album, Track) (no relvar wrapping)."""
        result = _expr_latex("Album join Track")
        assert result == r"\mathrm{Join}(Album, Track)"


# ---------------------------------------------------------------------------
# Generator — Divide
# ---------------------------------------------------------------------------


class TestDivideGenerator:
    r"""LaTeX generator emits \div for Divide nodes."""

    def test_divide(self) -> None:
        r"""R div S → R~\div~S."""
        result = _expr_latex("R div S")
        assert result == r"R~\div~S"

    def test_divide_named_relations(self) -> None:
        r"""R div S → R~\div~S (no relvar wrapping)."""
        result = _expr_latex("R div S")
        assert result == r"R~\div~S"


# ---------------------------------------------------------------------------
# Negative cases — malformed inputs
# ---------------------------------------------------------------------------


class TestAlgebraNegative:
    """Malformed algebra expressions raise ParserError with correct position."""

    def test_sigma_missing_bracket(self) -> None:
        """sigma(R) — missing '[' after sigma."""
        with pytest.raises(ParserError) as exc_info:
            Parser(_lex("sigma(R)")).parse()
        err = exc_info.value
        assert "Expected '[' after sigma" in err.message
        assert err.token.line == 1
        assert err.token.column >= 1

    def test_sigma_empty_bracket(self) -> None:
        """sigma[](R) — empty predicate bracket."""
        with pytest.raises(ParserError) as exc_info:
            Parser(_lex("sigma[](R)")).parse()
        err = exc_info.value
        assert "predicate" in err.message.lower()
        assert err.token.line == 1

    def test_sigma_unclosed_bracket(self) -> None:
        """sigma[p(R) — unclosed predicate bracket."""
        with pytest.raises(ParserError) as exc_info:
            Parser(_lex("sigma[p(R)")).parse()
        err = exc_info.value
        # Message must implicate the sigma/predicate bracket, not some
        # downstream parse error that happens to fire first.
        msg = err.message.lower()
        assert any(word in msg for word in ("sigma", "predicate", "]")), (
            f"unexpected error message: {err.message!r}"
        )
        assert err.token.line == 1

    def test_sigma_comparison_requires_right_operand(self) -> None:
        """sigma[x>](R) reports the missing operand at the closing bracket."""
        with pytest.raises(ParserError) as exc_info:
            Parser(_lex("sigma[x>](R)")).parse()
        assert exc_info.value.token.type == TokenType.RBRACKET

    @pytest.mark.parametrize("argument", ["f<1>", "f<1>>0", "f<1,2>"])
    def test_sigma_adjacent_sequence_hint(self, argument: str) -> None:
        with pytest.raises(ParserError) as exc_info:
            Parser(_lex(f"sigma[{argument}](R)")).parse()
        error = exc_info.value
        assert "f <1> or f(<1>)" in error.message
        assert error.token.line == 1
        assert error.token.column == 10

    def test_sigma_unclosed_ascii_sequence(self) -> None:
        """A '<' starting an operand still introduces a sequence."""
        with pytest.raises(ParserError) as exc_info:
            Parser(_lex("sigma[<1](R)")).parse()
        assert "close sequence literal" in exc_info.value.message

    def test_sigma_unclosed_relation_after_comparison(self) -> None:
        with pytest.raises(ParserError) as exc_info:
            Parser(_lex("sigma[x<1](R")).parse()
        assert "Expected ')' after sigma relation argument" in exc_info.value.message
        assert exc_info.value.token.type == TokenType.EOF

    def test_sigma_paren_free_is_valid(self) -> None:
        """sigma[p] R — paren-free form is now valid syntax."""
        node = _expr("sigma[p] R")
        assert isinstance(node, Restrict)
        assert isinstance(node.relation, Identifier)
        assert node.relation.name == "R"

    def test_pi_empty_attr_list(self) -> None:
        """pi[](R) — empty attribute list."""
        with pytest.raises(ParserError) as exc_info:
            Parser(_lex("pi[](R)")).parse()
        err = exc_info.value
        assert "attribute" in err.message.lower()
        assert err.token.line == 1

    def test_pi_non_identifier_attr(self) -> None:
        """pi[1](R) — numeric literal in attribute list is rejected."""
        with pytest.raises(ParserError) as exc_info:
            Parser(_lex("pi[1](R)")).parse()
        err = exc_info.value
        assert "attribute" in err.message.lower()
        assert err.token.line == 1

    def test_join_empty_subscript(self) -> None:
        """R join [] S — empty theta-join subscript."""
        with pytest.raises(ParserError) as exc_info:
            Parser(_lex("R join [] S")).parse()
        err = exc_info.value
        assert "predicate" in err.message.lower()
        assert err.token.line == 1


# ---------------------------------------------------------------------------
# Acceptance probes -- project/restrict, natural join, rename-then-join
# ---------------------------------------------------------------------------


class TestAlgebraAcceptanceProbes:
    """Acceptance probes for relational algebra rendering.

    These probes verify the canonical keyword-algebra rendering.
    Relation names render italic (default fuzz output).
    """

    def _gen(self, src: str) -> str:
        """Generate LaTeX for src."""
        gen = LaTeXGenerator(use_fuzz=True)
        ast = Parser(_lex(src)).parse()
        if isinstance(ast, Document):
            return gen.generate_document(ast)
        return gen.generate_expr(ast)

    def test_project_restrict(self) -> None:
        r"""pi[genre, label](sigma[rating >= 4](Artist)).

        Expected:
            \mathrm{Project}_{genre, label}(\mathrm{Restrict}_{rating \geq 4}(Artist))
        """
        result = self._gen("pi[genre, label](sigma[rating >= 4](Artist))")
        assert r"\mathrm{Project}_{genre, label}" in result
        assert r"\mathrm{Restrict}_{rating \geq 4}" in result
        assert "Artist" in result

    def test_natural_join(self) -> None:
        r"""Album join Artist — natural join.

        Expected: \mathrm{Join}(Album, Artist)
        """
        result = self._gen("Album join Artist")
        assert r"\mathrm{Join}(Album, Artist)" in result

    def test_rename_then_join(self) -> None:
        r"""pi[album](Album[album/name]) join Artist.

        Expected: Album[album/name] inside a \mathrm{Join}
        """
        result = self._gen("pi[album, genre, year](Album[album/name] join Artist)")
        assert "Album[album/name]" in result
        assert r"\mathrm{Join}(" in result


# ---------------------------------------------------------------------------
# Round-1 review fixes
# ---------------------------------------------------------------------------


class TestAttrNamePassthrough:
    """Attribute names in pi pass through as-is (no wrapping)."""

    def test_pi_decorated_attr(self) -> None:
        r"""pi[class'](R) — decorated attribute name passes through."""
        result = _expr_latex("pi[class'](R)")
        assert r"\mathrm{Project}_{class'}" in result

    def test_pi_plain_attr(self) -> None:
        r"""pi[name](R) → \mathrm{Project}_{name}(R)."""
        result = _expr_latex("pi[name](R)")
        assert result == r"\mathrm{Project}_{name}(R)"


class TestJoinPrecedence:
    """join binds tighter than union.

    R join S union T must parse as (R join S) union T, not
    R join (S union T).  Verified by inspecting the AST structure.
    """

    def test_join_binds_tighter_than_union(self) -> None:
        """R join S union T → BinaryOp('union', NaturalJoin(R, S), T)."""
        ast = _expr("R join S union T")
        assert isinstance(ast, BinaryOp)
        assert ast.operator == "union"
        assert isinstance(ast.left, NaturalJoin)
        assert isinstance(ast.left.left, Identifier)
        assert ast.left.left.name == "R"
        assert isinstance(ast.left.right, Identifier)
        assert ast.left.right.name == "S"
        assert isinstance(ast.right, Identifier)
        assert ast.right.name == "T"

    def test_intersect_binds_tighter_than_join(self) -> None:
        """R join S intersect T → NaturalJoin(R, intersect(S, T)).

        Call chain: ``_parse_cross`` (which handles join/div/cross) invokes
        ``_parse_intersect`` to parse each of its operands.  That means
        ``intersect`` resolves first inside each operand and therefore binds
        tighter than ``join``.
        """
        ast = _expr("R join S intersect T")
        assert isinstance(ast, NaturalJoin)
        assert isinstance(ast.left, Identifier)
        assert ast.left.name == "R"
        assert isinstance(ast.right, BinaryOp)
        assert ast.right.operator == "intersect"

    def test_pi_atom_feeds_join(self) -> None:
        """pi[a](R) join S → NaturalJoin(pi[a](R), S)."""
        ast = _expr("pi[a](R) join S")
        assert isinstance(ast, NaturalJoin)
        assert isinstance(ast.left, Project)
        assert isinstance(ast.right, Identifier)
        assert ast.right.name == "S"


# ---------------------------------------------------------------------------
# Regression: bowtie → join rename; \otimes → \mathrm{Join}
# ---------------------------------------------------------------------------


class TestJoinRenameRegression:
    r"""Regression: bowtie→join rename; \otimes→\mathrm{Join} emit.

    Added when the source keyword was renamed from ``bowtie`` to ``join``
    and the natural-join emission changed from ``R \otimes S`` to
    ``\mathrm{Join}(R, S)``, matching the Join/Restrict/Project vocabulary
    used by the other relational-algebra operators.
    """

    def test_natural_join_emits_mathrm_join(self) -> None:
        r"""R join S → \mathrm{Join}(R, S) (not \otimes)."""
        result = _expr_latex("R join S")
        assert result == r"\mathrm{Join}(R, S)"
        assert r"\otimes" not in result

    def test_theta_join_emits_mathrm_join_subscript(self) -> None:
        r"""R join [p] S → \mathrm{Join}_{p}(R, S)."""
        result = _expr_latex("R join [p] S")
        assert result == r"\mathrm{Join}_{p}(R, S)"

    def test_natural_join_three_way(self) -> None:
        r"""R join S join T is left-associative: Join(Join(R, S), T)."""
        result = _expr_latex("R join S join T")
        assert result == r"\mathrm{Join}(\mathrm{Join}(R, S), T)"

    def test_join_keyword_is_reserved(self) -> None:
        """'join' lexes to JOIN, not IDENTIFIER — it is reserved."""
        tokens = _lex("join")
        assert tokens[0].type == TokenType.JOIN
        assert tokens[0].value == "join"

    def test_bowtie_is_no_longer_a_keyword(self) -> None:
        """'bowtie' now lexes as IDENTIFIER (no longer reserved)."""
        tokens = _lex("bowtie")
        assert tokens[0].type == TokenType.IDENTIFIER
        assert tokens[0].value == "bowtie"
