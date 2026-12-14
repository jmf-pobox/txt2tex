"""Numeric tuple selection stays readable and is checked by fuzz."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

from txt2tex.ast_nodes import Abbreviation, Document
from txt2tex.cli import main, typecheck_fuzz
from txt2tex.codegen.projections import NumericProjectionError
from txt2tex.latex_gen import LaTeXGenerator
from txt2tex.lexer import Lexer
from txt2tex.parser import Parser
from txt2tex.repl import process_input

PAIR = (Path(__file__).parent / "bugs/bug114_numeric_projection.txt").read_text()
CAPTURE = """axdef
  n : N
where
  forall first : N; p : N cross N | p.1 = first => n = p.2
end
"""
TRIPLE = """given Song, Artist, Event
Play == Song cross Artist cross N
axdef
  plays : Event -> Play
  artist : Event -> Artist
where
  forall x : Event | artist(x) = (plays(x)).2
end
"""


def render(source: str, *, fuzz: bool = True) -> str:
    ast = Parser(Lexer(source).tokenize()).parse()
    return LaTeXGenerator(use_fuzz=fuzz).generate_document(ast)


def test_complete_pair_paragraph() -> None:
    tex = render(PAIR)
    checked, visible = tex.split("\\end{axdef}")
    assert checked.endswith(
        "\\begin{axdef}\nf : \\nat \\cross \\nat \\fun \\nat\n\\where\n"
        "\\forall p : \\nat \\cross \\nat @ f(p) = first(p) + second(p)\n"
    )
    assert r"\setbox0=\vbox{%" in checked
    assert r"\forall p : \nat \cross \nat @ f(p) = p.1 + p.2" in visible
    assert "nofuzz" not in tex.split(r"\begin{document}")[1].lower()


def test_alias_and_function_result() -> None:
    tex = render(TRIPLE)
    assert r"pickThreeTwo[A,B,C] == (\lambda a:A; b:B; c:C @ b)" in tex
    assert "artist(x) = pickThreeTwo(plays(x))" in tex
    assert "artist(x) = plays(x).2" in tex


def test_pair_toolkit_name_shadowed() -> None:
    tex = render(CAPTURE)
    assert r"pickTwoOne[A,B] == (\lambda a:A; b:B @ a)" in tex
    assert "pickTwoOne(p) = first" in tex
    assert "n = second(p)" in tex


def test_toolkit_reference_is_not_a_binder() -> None:
    tex = render("zed\n T == N cross N\n forall p : T | p.1 = first(p)\nend")
    assert "first(p) = first(p)" in tex


def test_binding_comprehension_uses_one_hidden_copy() -> None:
    tex = render("Ages == { q : N cross N cross N . {| x == q.1, y == q.3 |} }")
    checked, visible = tex.split(r"\noindent")
    assert checked.count(r"\setbox0=\vbox{%") == 1
    assert "@ (pickThreeOne(q), pickThreeThree(q))" in checked
    assert r"\lblot~x == q.1, y == q.3~\rblot" in visible


def test_instantiated_product_alias() -> None:
    tex = render(
        "[X] Trip == X cross X cross X\naxdef\n p : Trip[N]\nwhere\n p.2 = 1\nend"
    )
    assert "pickThreeTwo(p) = 1" in tex


def test_fresh_helper_reused_across_paragraphs() -> None:
    tex = render("n == (1,2,3).2\nm == (3,4,5).2\npickThreeTwo == 4")
    assert tex.count(r"\lambda a:A; b:B; c:C @ b") == 1
    assert "pickThreeTwo[A,B,C]" not in tex
    assert "n == pickThreeTwoX(" in tex
    assert "m == pickThreeTwoX(" in tex


@pytest.mark.parametrize(
    ("source", "checked", "visible"),
    [
        ("schema S\n p : N cross N\nwhere\n p.1 = 1\nend", "first(p) = 1", "p.1 = 1"),
        (
            "gendef [X]\n p : X cross X\nwhere\n p.2 = p.1\nend",
            "second(p) = first(p)",
            "p.2 = p.1",
        ),
        ("zed\n forall p : N cross N | p.1 = 0\nend", "first(p) = 0", "p.1 = 0"),
        ("f == lambda p : N cross N . p.1", "first(p)", "p.1"),
        ("S defs [ p : N cross N | p.2 = 1 ]", "second(p) = 1", "p.2 = 1"),
        (
            "given A\n{ x : N; p : N cross N | p.1 = x . p.2 }",
            "first(p) = x @ second(p)",
            "p.1 = x @ p.2",
        ),
        (
            "axdef\n p : N cross (N cross N)\nwhere\n p.2.1 = 0\nend",
            "first(second(p))",
            "p.2.1",
        ),
    ],
)
def test_checked_forms(source: str, checked: str, visible: str) -> None:
    tex = render(source)
    assert tex.index(checked) < tex.index(visible)


def test_pk_has_one_checked_schema() -> None:
    tex = render("schema S\n pk p : N cross N\nwhere\n p.1 = 1\nend")
    checked, visible = tex.split(r"\begin{schemapk}{S}")
    assert checked.count(r"\begin{schema}{S}") == 1
    assert "first(p) = 1" in checked
    assert "p.1" not in checked
    assert r"\underline{p}" in visible
    assert "p.1 = 1" in visible


def test_local_shadowing() -> None:
    tex = render(
        "axdef\n p : N cross N\nwhere\n"
        " forall p : N cross N cross N | p.1 = 1\n p.2 = 2\nend"
    )
    assert "pickThreeOne(p) = 1" in tex
    assert "second(p) = 2" in tex


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("n == p.2", "arity"),
        ("n == (1,2).3", "arity 2"),
        ("axdef\n p : (N cross N) cross N\nwhere\n p.3 = 1\nend", "arity 2"),
        ("p == (1,2)\nn == lambda p : N . p.1", "arity"),
        ("schema S\n p : N cross N\nend\nn == p.1", "arity"),
        ("zed\n forall (x,y) : N cross N | x.1 = y\nend", "arity"),
        ("zed\n forall (x,y) : N cross N cross N | x.1 = y\nend", "arity"),
    ],
)
def test_reject_unproven_selection(source: str, message: str) -> None:
    with pytest.raises(NumericProjectionError, match=rf"line \d+.*{message}"):
        render(source)


def test_unknown_arity_suggests_a_checked_declaration() -> None:
    with pytest.raises(NumericProjectionError, match="cannot infer tuple arity") as exc:
        render("n == p.2")
    message = str(exc.value)
    assert "explicit product such as 'p : A cross B'" in message
    assert "--zed" not in message
    assert "NOFUZZ" not in message


def test_unchecked_forms() -> None:
    assert "p.2" in render("p.2")
    assert "p.2" in render("n == p.2", fuzz=False)
    assert "n == p.2" in render("NOFUZZ: external context\nn == p.2")
    assert "n == p.name" in render("n == p.name")


@pytest.mark.skipif(not shutil.which("fuzz"), reason="requires fuzz")
@pytest.mark.parametrize(
    ("box", "status"),
    [
        (PAIR, 1),
        ("axdef\n p : N cross N cross N\nwhere\n p.2 = 5\nend", 1),
        ("schema S\n pk p : N cross N\nwhere\n p.1 = 0\nend", 1),
        ("n == (1,2,3).2", 1),
        ("axdef\n p : N cross N\n n : N\nwhere\n p.2 = n^2\nend", 0),
        ("n == p.2", 0),
    ],
)
def test_cli_projection_waiver(
    box: str,
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = tmp_path / "waived.txt"
    source.write_text(f"NOFUZZ: test waiver\n{box}")
    monkeypatch.setattr(sys, "argv", ["txt2tex", str(source), "--tex-only"])
    assert main() == status
    if status:
        assert "use a plain box instead" in capsys.readouterr().err


def test_waiver_does_not_hide_known_bounds_error() -> None:
    with pytest.raises(NumericProjectionError, match="outside arity 2"):
        render("NOFUZZ: unknown arity\nn == x.1 + (1,2).3")


def test_waiver_probe_has_private_helpers_and_declarations() -> None:
    source = (
        "Triple == N cross N cross N\n"
        "NOFUZZ: test waiver\naxdef\n p : Triple\nwhere\n p.2 = 1\nend\n"
        "n == (1,2,3).2\n"
        "NOFUZZ: second waiver\nm == (4,5,6).2\n"
    )
    gen = LaTeXGenerator(use_fuzz=True)
    tex = gen.generate_document(Parser(Lexer(source).tokenize()).parse())
    first, second = gen.nofuzz_lint_items
    assert "pickThreeTwo(p) = 1" in first.probe_snippet
    assert "pickThreeTwo((4, 5, 6))" in second.probe_snippet
    for snippet in (first.probe_snippet, second.probe_snippet, tex):
        assert snippet.count(r"\lambda a:A; b:B; c:C @ b") == 1
    assert "p.2 = 1" in tex
    assert "pickThreeTwo(p)" not in tex
    with pytest.raises(NumericProjectionError, match="cannot infer tuple arity"):
        render(source + "other == p.2")


def test_repl_resets_scope(capsys: pytest.CaptureFixture[str]) -> None:
    gen = LaTeXGenerator(use_fuzz=True)
    assert process_input("p == (1,2)\nn == p.1", gen, latex_only=True)
    assert "first(p)" in capsys.readouterr().out
    assert not process_input("n == p.1", gen, latex_only=True)
    assert "arity" in capsys.readouterr().err


def test_failed_check_does_not_change_display_math() -> None:
    ast = Parser(Lexer("n == (1,2).1 + p.1").tokenize()).parse()
    assert isinstance(ast, Document)
    item = ast.items[0]
    assert isinstance(item, Abbreviation)
    gen = LaTeXGenerator(use_fuzz=True)
    with pytest.raises(NumericProjectionError, match="arity"):
        gen.generate_fragment(ast)
    assert gen.generate_expr(item.expression) == "(1, 2).1 + p.1"


def test_cli_invalid_position(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "invalid.txt"
    source.write_text("n == (1,2).3")
    monkeypatch.setattr(sys, "argv", ["txt2tex", str(source), "--tex-only"])
    assert main() == 1
    assert "line 1: tuple projection .3 is outside arity 2" in capsys.readouterr().err
    assert not source.with_suffix(".tex").exists()


@pytest.mark.skipif(not shutil.which("fuzz"), reason="requires fuzz")
@pytest.mark.parametrize("source", [PAIR, TRIPLE, CAPTURE])
def test_fuzz_checks_component_type(
    tmp_path: Path, source: str, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "projection.tex"
    path.write_text(render(source))
    assert typecheck_fuzz(path)
    if source == TRIPLE:
        path.write_text(render(source.replace("Event -> Artist", "Event -> Song")))
        assert not typecheck_fuzz(path)
        errors = capsys.readouterr().err
        assert "Artist" in errors
        assert "Song" in errors
