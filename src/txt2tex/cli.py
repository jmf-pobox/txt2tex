"""Command-line interface for txt2tex."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from txt2tex.__version__ import __version__
from txt2tex.codegen.numeric_superscript import NumericSuperscriptError
from txt2tex.codegen.paragraphs import (
    NoFuzzLintItem,
    NoFuzzUnsupportedError,
    RaInZedError,
)
from txt2tex.codegen.projections import NumericProjectionError
from txt2tex.codegen.text_pipeline import InlineMathError
from txt2tex.compile import compile_pdf, copy_latex_files, format_tex, get_latex_dir
from txt2tex.errors import ErrorFormatter
from txt2tex.latex_gen import LaTeXGenerator
from txt2tex.lexer import Lexer, LexerError
from txt2tex.parser import Parser, ParserError
from txt2tex.repl import repl_main

# Re-export for backward compatibility
__all__ = ["compile_pdf", "copy_latex_files", "format_tex", "get_latex_dir", "main"]


def typecheck_fuzz(tex_path: Path) -> bool:
    """Run fuzz typechecker on a .tex file.

    Args:
        tex_path: Path to the .tex file

    Returns:
        True if typechecking passed, False otherwise
    """
    fuzz = shutil.which("fuzz")
    if fuzz is None:
        return True  # Skip if not available

    work_dir = tex_path.parent

    # Copy .sty files for fuzz
    copied_files = copy_latex_files(work_dir)

    try:
        result = subprocess.run(  # noqa: S603
            [fuzz, tex_path.name],
            cwd=work_dir,
            capture_output=True,
            text=True,
            check=False,
        )

        if result.returncode != 0:
            print("Type checking failed:", file=sys.stderr)
            # Show fuzz output (it contains the errors)
            if result.stdout:
                print(result.stdout, file=sys.stderr)
            if result.stderr:
                print(result.stderr, file=sys.stderr)
            return False

        print("Type checking: passed")
        return True

    finally:
        # Clean up copied files
        for copied in copied_files:
            copied.unlink(missing_ok=True)


def lint_nofuzz_block(item: NoFuzzLintItem) -> bool | None:
    """Check whether a NOFUZZ box's body genuinely fails fuzz on its own.

    NOFUZZ exists to waive genuine Z content fuzz cannot parse.  A box
    whose body type-checks cleanly in isolation is a mislabeled waiver —
    it should be a plain checked box instead.  This probes exactly that:
    ``item.probe_snippet`` is already a complete, self-contained checked
    fragment (``\\begin{axdef}...\\end{axdef}``, ``\\begin{zed}...\\end{zed}``,
    or ``\\begin{schema}{name}...\\end{schema}``, matching the NOFUZZ box's
    own kind) -- this drops it into a minimal fuzz document and runs the
    ``fuzz`` binary.

    Args:
        item: The NOFUZZ box's checked-form probe, staged during codegen.

    Returns:
        True if fuzz rejected the body with a genuine parse/type error
            (the waiver is justified).
        False if fuzz accepted the body cleanly, or rejected it *only* on
            undeclared identifiers -- the probe is the box in isolation, so
            an undeclared-name failure means the body may well be checkable
            in context (a mislabeled waiver), not genuinely unparseable Z.
        None if the fuzz binary is not installed (lint skipped).
    """
    fuzz = shutil.which("fuzz")
    if fuzz is None:
        return None

    probe = (
        "\\documentclass[a4paper,10pt,fleqn]{article}\n"
        "\\usepackage{fuzz}\n"
        "\\usepackage{schemapk}\n"
        "\\usepackage{zed-maths}\n"
        "\\usepackage{zed-proof}\n"
        "\\begin{document}\n"
        f"{item.probe_snippet}\n"
        "\\end{document}\n"
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        work_dir = Path(tmpdir)
        tex_path = work_dir / "nofuzz_probe.tex"
        tex_path.write_text(probe)
        copied_files = copy_latex_files(work_dir)
        try:
            result = subprocess.run(  # noqa: S603
                [fuzz, tex_path.name],
                cwd=work_dir,
                capture_output=True,
                text=True,
                errors="replace",
                check=False,
            )
        finally:
            for copied in copied_files:
                copied.unlink(missing_ok=True)

    output = f"{result.stdout}\n{result.stderr}"
    if result.returncode == 0:
        return False
    # The probe is the box in isolation, so it can fail merely because it
    # references names declared elsewhere in the document ("Identifier X is
    # not declared") rather than because its own Z is unparseable. Only a
    # genuine parse/type error justifies the waiver. fuzz reports every error
    # (not just the first), so a failure whose error lines are *all*
    # undeclared-name errors means the body is otherwise checkable in context.
    error_lines = [ln for ln in output.splitlines() if ln.lstrip().startswith('"')]
    if not error_lines:
        return True
    return any("is not declared" not in ln for ln in error_lines)


def _check_latex_package(pdflatex: str, package: str) -> bool:
    """Check if a LaTeX package is available."""
    test_doc = (
        f"\\documentclass{{article}}\n"
        f"\\usepackage{{{package}}}\n"
        f"\\begin{{document}}\ntest\n\\end{{document}}\n"
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        tex_file = Path(tmpdir) / "test.tex"
        tex_file.write_text(test_doc)

        result = subprocess.run(  # noqa: S603
            [pdflatex, "-interaction=batchmode", "-halt-on-error", "test.tex"],
            cwd=tmpdir,
            capture_output=True,
            check=False,
        )
        return result.returncode == 0


def check_environment() -> int:
    """Check for required and optional dependencies."""
    print("txt2tex environment check")
    print("=" * 40)

    all_ok = True

    # Check pdflatex (required for PDF)
    pdflatex = shutil.which("pdflatex")
    if pdflatex:
        print(f"✓ pdflatex: {pdflatex}")
    else:
        print("✗ pdflatex: NOT FOUND (required for PDF generation)")
        all_ok = False

    # Check required LaTeX packages (only if pdflatex found)
    if pdflatex:
        required_packages = ["adjustbox", "natbib", "geometry", "amsfonts", "hyperref"]
        print("\nLaTeX packages:")
        for pkg in required_packages:
            if _check_latex_package(pdflatex, pkg):
                print(f"  ✓ {pkg}")
            else:
                print(f"  ✗ {pkg}: NOT FOUND")
                all_ok = False

    # Check latexmk (optional, but recommended)
    print("\nOptional tools:")
    latexmk = shutil.which("latexmk")
    if latexmk:
        print(f"  ✓ latexmk: {latexmk}")
    else:
        print("  ○ latexmk: not found (recommended for bibliography)")

    # Check bibtex (optional)
    bibtex = shutil.which("bibtex")
    if bibtex:
        print(f"  ✓ bibtex: {bibtex}")
    else:
        print("  ○ bibtex: not found (for bibliography)")

    # Check fuzz (optional)
    fuzz = shutil.which("fuzz")
    if fuzz:
        print(f"  ✓ fuzz: {fuzz}")
    else:
        print("  ○ fuzz: not found (for Z notation type checking)")

    print("\n" + "=" * 40)
    if all_ok:
        print("Environment OK - ready for PDF generation")
        return 0

    print("Missing required dependencies - use --tex-only or install LaTeX")
    print("On Ubuntu/Debian: sudo apt install texlive-latex-extra")
    print("On macOS: Install MacTeX from https://www.tug.org/mactex/")
    return 1


_EPILOG = """\
modes:
  txt2tex FILE.txt      read FILE.txt, write FILE.tex, compile FILE.pdf (default)
  txt2tex --tex-only FILE.txt
                        write FILE.tex only; skip PDF compilation
  txt2tex -i            interactive REPL; no input file required
  txt2tex --check-env   report LaTeX/fuzz dependencies and exit

The default mode runs fuzz type-checking (if fuzz is installed) before
compiling. Use --zed to switch from fuzz to the zed-* package family."""


def main() -> int:
    """Main entry point for txt2tex CLI."""
    parser = argparse.ArgumentParser(
        description="Convert whiteboard notation to LaTeX",
        prog="txt2tex",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=_EPILOG,
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "input",
        type=Path,
        nargs="?",
        help="Input text file with whiteboard notation",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output LaTeX file (default: input with .tex extension)",
    )
    parser.add_argument(
        "--zed",
        action="store_true",
        help="Use zed-* packages instead of fuzz package (fuzz is default)",
    )
    parser.add_argument(
        "--toc-parts",
        action="store_true",
        help="Force parts (a, b, c) into the TOC, overriding CONTENTS: depth",
    )
    parser.add_argument(
        "--no-warn-overflow",
        action="store_true",
        help="Disable warnings for lines that may overflow page margins",
    )
    parser.add_argument(
        "--overflow-threshold",
        type=int,
        default=None,
        metavar="N",
        help="LaTeX character threshold for overflow warnings (default: 100)",
    )
    parser.add_argument(
        "--tex-only",
        action="store_true",
        help="Generate LaTeX only, do not compile to PDF",
    )
    parser.add_argument(
        "--keep-aux",
        action="store_true",
        help="Keep auxiliary files (.aux, .log, etc.) after PDF compilation",
    )
    parser.add_argument(
        "--format",
        action="store_true",
        help="Format generated .tex file with tex-fmt (if available)",
    )
    parser.add_argument(
        "--check-env",
        action="store_true",
        help="Check for required dependencies (LaTeX, fuzz) and exit",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Start interactive REPL mode",
    )
    args = parser.parse_args()

    # Handle --check-env
    if args.check_env:
        return check_environment()

    # Handle --interactive
    if args.interactive:
        return repl_main(use_fuzz=not args.zed)

    # Require input file for normal operation
    if args.input is None:
        parser.error(
            "input file required (use -i for REPL, --check-env to verify deps)"
        )

    # Check for pdflatex early unless --tex-only
    if not args.tex_only and shutil.which("pdflatex") is None:
        print(
            "Error: pdflatex not found. Install a LaTeX distribution "
            "(e.g., TeX Live, MacTeX, MiKTeX), or use --tex-only.",
            file=sys.stderr,
        )
        return 1

    # Read input
    try:
        text = args.input.read_text()
    except FileNotFoundError:
        print(f"Error: Input file not found: {args.input}", file=sys.stderr)
        return 1
    except PermissionError:
        print(f"Error: Permission denied reading: {args.input}", file=sys.stderr)
        return 1
    except IsADirectoryError:
        print(f"Error: Expected a file, got a directory: {args.input}", file=sys.stderr)
        return 1
    except UnicodeDecodeError as e:
        print(f"Error: File encoding issue: {e}", file=sys.stderr)
        return 1

    # Process
    formatter = ErrorFormatter(text)
    try:
        lexer = Lexer(text)
        tokens = lexer.tokenize()

        parser_obj = Parser(tokens)
        ast = parser_obj.parse()
    except LexerError as e:
        formatted = formatter.format_error(e.message, e.line, e.column)
        print(formatted, file=sys.stderr)
        return 1
    except ParserError as e:
        formatted = formatter.format_error(e.message, e.token.line, e.token.column)
        print(formatted, file=sys.stderr)
        return 1

    # LaTeX generation
    generator = LaTeXGenerator(
        use_fuzz=not args.zed,
        toc_parts=args.toc_parts,
        warn_overflow=not args.no_warn_overflow,
        overflow_threshold=args.overflow_threshold,
    )
    try:
        latex = generator.generate_document(ast)
    except InlineMathError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except RaInZedError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except NoFuzzUnsupportedError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except (NumericSuperscriptError, NumericProjectionError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    # Emit any overflow warnings
    generator.emit_warnings()

    # Write output
    output_path = args.output or args.input.with_suffix(".tex")
    try:
        output_path.write_text(latex)
        print(f"Generated: {output_path}")
    except PermissionError:
        print(f"Error: Permission denied writing: {output_path}", file=sys.stderr)
        return 1
    except IsADirectoryError:
        print(f"Error: Cannot write to directory: {output_path}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"Error writing output file: {e}", file=sys.stderr)
        return 1

    # Format with tex-fmt (if requested)
    if args.format:
        format_tex(output_path)

    # Lint NOFUZZ blocks: each one must genuinely fail fuzz on its own — a
    # block that type-checks cleanly in isolation is a mislabeled waiver.
    # Skips gracefully (with a note) when fuzz is not installed, same
    # degradation as the full-document typecheck below.
    if not args.zed:
        fuzz_missing_noted = False
        for nofuzz_item in generator.nofuzz_lint_items:
            outcome = lint_nofuzz_block(nofuzz_item)
            if outcome is None:
                if not fuzz_missing_noted:
                    print(
                        "Note: fuzz typechecker not found. Skipping NOFUZZ lint.",
                        file=sys.stderr,
                    )
                    fuzz_missing_noted = True
                continue
            if outcome is False:
                print(
                    f"Error: NOFUZZ block at line {nofuzz_item.line} "
                    "type-checks cleanly (or fails only on names declared "
                    "elsewhere in the document) — use a plain box instead; "
                    "NOFUZZ is only for content fuzz genuinely cannot parse.",
                    file=sys.stderr,
                )
                return 1

    # Type check with fuzz (if available and using fuzz package)
    if not args.zed:
        if shutil.which("fuzz") is not None:
            if not typecheck_fuzz(output_path):
                return 1
        else:
            print(
                "Note: fuzz typechecker not found. Skipping type checking.",
                file=sys.stderr,
            )
            print(
                "      Install from: https://github.com/jmf-pobox/fuzz",
                file=sys.stderr,
            )

    # Compile to PDF unless --tex-only
    if not args.tex_only:
        print(f"Compiling: {output_path.with_suffix('.pdf')}")
        if not compile_pdf(output_path, keep_aux=args.keep_aux):
            return 1
        print(f"Generated: {output_path.with_suffix('.pdf')}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
