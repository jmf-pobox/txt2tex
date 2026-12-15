# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.3.1] - 2026-12-15

### Fixed

- Inside `sigma[...]`, `price<10` now works without spaces, and
  `sigma[x<1 land y>2](R)` reads both comparisons correctly.
  To pass a sequence inside a selection, replace `f<1>` with `f <1>`,
  `f(<1>)` or `f⟨1⟩`. ([#121](https://github.com/jmf-pobox/txt2tex/issues/121),
  [contributed by @maoji-y](https://github.com/jmf-pobox/txt2tex/pull/135))

## [2.3.0] - 2026-12-14

### Changed

- **Python 3.13 or later is required.** Python 3.12 users can continue to
  use txt2tex 2.2.2. CI tests Python 3.13, 3.14 and 3.15. Development and
  the fuzz CI job use Python 3.15.
- The installer looks for a supported Python on your PATH or in uv's
  managed installations. It can upgrade a working pipx installation in
  place and rebuild one that depends on an unsupported interpreter.

### Fixed

- **Numeric tuple projections inside predicates** ([#114](https://github.com/jmf-pobox/txt2tex/issues/114)).
  `p.1` selects a component; a spaced dot can still introduce the body of
  a quantifier or comprehension. For a known tuple shape, the PDF retains
  the numeric selection and fuzz checks an equivalent projection function.
- The CLI rejects an unnecessary `NOFUZZ:` waiver when the translated
  projection can be checked. Remove the waiver to keep the box checked.

### Documentation

- Clarify that `f x` and `f(x)` are equivalent and that `f x y` applies
  the result of `f x` to `y`.

## [2.2.2] - 2026-12-03

### Fixed

- **`sigma[price>10](Item)` now accepts `>` without spaces.** A closing
  `>` inside an ASCII sequence still closes that sequence. An unspaced `<`
  still needs spaces: write `sigma[price < 10](Item)`. ([#121](https://github.com/jmf-pobox/txt2tex/issues/121))
- **`examples/Makefile` builds every example directory and stops on the first
  failure.** Directories 11, 12, 13, 16, 17 and user_guide were missing from the
  per-directory targets, later files in a directory ran from the wrong working
  directory, and a failed file did not fail the build.
- **REPL `.clear` no longer crashes when the clear command is missing.** The
  command now runs through `subprocess.run` with an argument list instead of the
  deprecated `os.system`. A missing or unexecutable `clear` is ignored rather
  than ending the session. On Windows the shell is resolved from `%COMSPEC%`,
  falling back to `%SystemRoot%\System32\cmd.exe`, so a `cmd.exe` in the working
  directory is never run in its place.

### Documentation

- **README is for users; developer material moved to `CONTRIBUTING.md`.**
  Setup, quality gates, tests, examples, release steps, deferred lint rules and
  the agent team now live in `CONTRIBUTING.md`, which merges the former
  `docs/development/{DEVELOPER,TOOL-PyPI,NAMING_STANDARDS,CODE_REVIEW,TEST_PLAN}.md`.
  `IDE_SETUP.md` and `RESERVED_WORDS.md` moved to `docs/guides/`.
- **Developer docs consolidated; open work tracked in GitHub Issues.**
  `docs/guides/MISSING_FEATURES.md` now lists only open gaps and limitations,
  each linked to its issue. The planning documents `docs/DESIGN-ROADMAP.md`,
  `docs/PHASE1-PLAN.md` and `docs/development/PLAN_text_inline_math.md` are
  removed; `docs/DESIGN.md` carries the module layout and links the roadmap
  issue. The bug-fixture index in `tests/bugs/README.md` is trimmed to a
  fixture list.

### Changed

- **Removed references to third-party course material from docs, examples and
  tests.** Exercise labels, lecture numbering, course names and slide citations
  are gone; the affected examples now use neutral domains (albums, artists,
  tracks).
- **Dev toolchain upgraded.** ruff 0.17.1, mypy 2.4.0, pyright 1.1.414 and
  pytest 9.1.1 are the new floors in the `dev` group. ruff 0.17 formats Python
  code blocks inside Markdown, so three docs were reformatted. Four paths are
  excluded where the reformat made the docs harder to read: two docs with
  compact keyword sets, one pseudo-code prompt, and ethos-managed content.
- **Dependabot version updates now work.** The Python entry switched from the
  `pip` ecosystem, which cannot read `uv.lock`, to `uv`. Tool bumps arrive as one
  grouped PR.
- **fuzz CI gate builds on C23-default compilers.** The workflow compiles fuzz
  with `-std=gnu17`, because GCC 15 on ubuntu-26.04 defaults to C23, where
  fuzz's own `bool` typedef no longer compiles. The build cache key now includes
  the compiler flags.

### Removed

- **Machine-local and private files are no longer tracked.** `.env`, ethos
  agent session logs and mission records, and internal hand-off notes left the
  repository and are now gitignored. `tests/test_repo_hygiene.py` fails if any
  of them is committed again.

## [2.2.1] - 2026-07-11

### Changed

- **Numeric exponentiation heading into a fuzz-checked box now errors clearly.**
  `x^2` with a numeric base compiles to fuzz's `\bsup … \esup`, which fuzz reads
  as *relational iteration* (`iter 2 x`) and rejects — Z has no numeric
  exponentiation operator. Instead of surfacing the raw fuzz diagnostic, txt2tex
  now raises a source-line error naming the offending expression and suggesting
  the `x * x` rewrite (or `NOFUZZ:` / `--zed`). The classifier flags **only
  provably-numeric bases**, so genuine relational iteration `r^2` (with
  `r : X ↔ X`) is unaffected and still type-checks.

### Fixed

- **Membership before a bullet now parses.** A quantifier/comprehension of the
  form `forall x : N | x elem S . y elem T` failed with "Expected ')'": a spaced
  dot after a *free identifier* was mis-read as a field projection (`S.y`)
  because `elem`/`notin` sit in the projection-follower set. Field selection now
  requires the base to be a declared variable (Z RM §3.16), so the `.` is
  correctly recognised as the bullet. Restored three regression fixtures, and
  corrected a live example (`11_mu_operator` was rendering `x ∈ S.f(x)` instead
  of the bullet `x ∈ S • f(x)`).
- **Nested superscripts render with visible parentheses.** `(x^2)^3` emitted
  invisible LaTeX grouping (`{x^2}^3`), losing the parentheses a reader needs —
  and fuzz rejected the brace form outright. It now emits `(x^2)^3`, which also
  makes valid relational `(r^2)^3` iteration type-check.
- **Unicode symbols in section titles and prose now render.** A literal `μ`
  (or other Unicode math/Greek symbol) in a `=== … ===` title or `TEXT:`/
  `PURETEXT:` prose passed through untranslated, breaking pdflatex and silently
  dropping the glyph from the PDF. Such symbols are now emitted as
  `\ensuremath{\mu}` etc. via the existing Unicode-alternatives table.
- **`join` reserved as a free-type constructor name.** `join` became a reserved
  relational-algebra keyword, so a free type using it as a branch name failed;
  the reserved words are now documented and the affected fixture renamed.

### Added

- **`make fuzz-check` gate + fuzz in CI.** A non-destructive target that
  generates every example into a scratch dir and type-checks it with fuzz,
  failing on any unexpected error, wired into CI (fuzz built from a
  commit-pinned Spivoxity/fuzz source, least-privilege token). Guards against
  broken Z shipping in the examples.

## [2.2.0] - 2026-07-05

### Added

- **`CODE:` — general verbatim code block.** For embedding source code (SQL,
  and the like) in a document. The body is captured verbatim until a line that
  is exactly `END`, and — unlike `B:` — that terminating `END` is **consumed,
  not rendered**:

  ```text
  CODE:
  CREATE FUNCTION f() RETURNS trigger AS $$
  BEGIN
      IF NEW.x IS NULL THEN
          RAISE EXCEPTION 'no';
      END IF;
      RETURN NEW;
  END;
  $$ LANGUAGE plpgsql;
  END
  ```

  Lines that merely start with `END` — `END;`, `END IF;`, `END LOOP;` — are
  code and are preserved; only a bare `END` line terminates the block. Renders
  as `\begin{verbatim}…\end{verbatim}`, identical formatting to `B:`. A missing
  terminator is a lexer error, and a literal `\end{verbatim}` in the body is
  rejected (same safety posture as `B:`).

  `B:` remains the B-Method machine block, which renders its terminating `END`
  on purpose (it is B-Method's own keyword); `CODE:` is the right choice for
  general code that should not show a trailing `END`.

## [2.1.0] - 2026-07-05

### Added

- **`NOFUZZ:` — mark a single Z box as rendered-but-not-type-checked.** For
  genuine Z that fuzz's grammar cannot parse — the canonical case being numeric
  exponentiation `n^2`, which the Z toolkit has no operator for (fuzz reads `^`
  as *relational iteration*, so `n = n^2` with `n : N` is a type error even
  though it is the intended mathematics). Syntax is a one-line modifier prefix
  carrying a mandatory reason:

  ```text
  NOFUZZ: fuzz reads ^ as relational iteration, not exponentiation
  axdef
    square : N -> N
  where
    forall n : N | square(n) = n^2
  end
  ```

  The box renders **visually identical to the checked box of the same kind** —
  no banner, no special frame — with one mandatory, non-suppressible italic note
  directly beneath it: `† not type-checked — <reason>`. fuzz skips the box
  entirely (it is emitted in a fuzz-invisible twin environment —
  `axdefnofuzz` / `zednofuzz` / `schemanofuzz`), so the rest of the document
  still type-checks.
- **Reject-if-clean lint.** `NOFUZZ:` is only for content fuzz genuinely cannot
  check. If the wrapped content type-checks cleanly, the build fails
  (`NOFUZZ block at line N type-checks cleanly under fuzz — use a plain box
  instead`), so a `NOFUZZ:` waiver cannot paper over a real error.
- Supported box kinds: `axdef`, `schema`, and `zed`-paragraphs (abbreviations,
  given sets, free types). `gendef` is deferred — marking one raises a clear
  "not yet implemented" error rather than emitting an undefined environment.

## [2.0.5] - 2026-07-05

### Fixed

- **`o9` (relational composition) rendered `\semi` instead of `\comp` inside a
  consolidated `zed` box.** A top-level abbreviation such as `f == g o9 h` that
  got consolidated into a shared `\begin{zed}` box generated its expression with
  `_in_z_paragraph=False` — the consolidation renderer (`_generate_zed_content`)
  never set the Z-paragraph flag, so `o9` fell through to the display-math form
  `\semi`, which fuzz rejects for function/relation composition (`\semi` is
  schema-only). `_generate_zed_content` now sets the context, so `o9` correctly
  emits `\comp` and type-checks. Surfaced by a fuzz-check sweep of the examples.
- **Three examples were not fuzz-checkable; now fixed:** `cartesian_tuples`
  (bare set-comprehension binder `{ x | … }` → typed `{ x : T | … }`, and a
  misused `x^2` → `x*x`), `relational_image` (undeclared `Person`/`parentOf` →
  declared), and `schema_rename` (rename brackets were `[old/new]`; Z RM §3.11
  and fuzz require `[new/old]` — inverted the pairs and the backwards
  explanatory comments).

## [2.0.4] - 2026-07-04

### Fixed

- **`P1`/`F1` emitted a braced subscript that fuzz rejects.** The non-empty
  power set `P1` (ℙ₁) and non-empty finite set `F1` (𝔽₁) rendered as
  `\power_{1}` / `\finset_{1}`; fuzz rejects a braced subscript on these macros
  (`Syntax error at symbol "_"`), so any spec using `P1`/`F1` failed
  type-checking and PDF generation — including the shipped example
  `examples/06_definitions/axdef_demo`. Now emits the unbraced `\power_1` /
  `\finset_1`, which fuzz accepts. (#93)
- **Docs:** `examples/05_sets/README.md` still documented the pre-migration `in`
  membership keyword (`x in A`, "membership (`in`, `notin`)"); following it
  produced parse errors. Updated to `elem` — the current lexer keyword — keeping
  `notin` (which is unchanged). (#94)

## [2.0.3] - 2026-07-04

### Fixed

- **Display-math indentation now matches the `zed` path.** A
  set-comprehension/quantifier that renders as unboxed **display math** (because
  it yields a binding `⟨…⟩` or contains relational algebra, so it can't sit in a
  fuzz `zed` box) used to wrap *each* comprehension in its own `\begin{array}`
  and break with a bare `\\` — producing ragged, staircased indentation with
  nested arrays on different left edges, unlike the same construct in a `zed`
  block. It now wraps the whole expression in **one** `\begin{array}{l}` and
  emits binding-depth `\t{depth}` at every break, so the display form reads
  line-for-line like the boxed form, differing only in the yielded value. This
  also fixed three `_has_line_breaks` gaps the change exposed (`Quantifier`
  bullet/expression child, `SetComprehension` own pipe/bullet flags, and
  `ExtendAggregate`). Layout only — fuzz's type checker ignores `\t{n}`, so
  type-checking is unaffected. Extends the 2.0.2 binding-depth ADR to the
  display-math path; see `docs/DESIGN.md`.

## [2.0.2] - 2026-07-04

### Fixed

- **Z-paragraph indentation now tracks binding depth.** Inside a `zed`/`axdef`/
  `gendef`/`schema` block, a wrapped set-comprehension body used to render at a
  hardcoded one-tab indent (`\t1`), regardless of nesting. This made a
  comprehension body sit flush with the surrounding predicate (you could not see
  what was inside the `{…}`) and, when the comprehension was nested more than one
  level deep, produced non-monotonic "zig-zag" indentation. A set comprehension
  is now treated as a binder (like a quantifier, Z RM §3.9): its body indents one
  tab deeper than the `{` that opens it, and every line of that body sits at that
  one level. The rule applies uniformly to quantifiers, comprehensions, schema
  `where` predicates, and axdef/gendef predicates. Break points are unchanged;
  only the `\t{n}` level is now depth-aware. Layout only — fuzz's type checker
  ignores `\t{n}`, so type-checking is unaffected. See the ADR in `docs/DESIGN.md`.

## [2.0.1] - 2026-07-04

### Fixed

- **Reject relational-algebra constructs inside boxed Z environments** (`zed`,
  `axdef`, `gendef`, `schema`, `syntax`, and horizontal definitions) with an
  actionable error instead of emitting invalid Z that `fuzz` rejects with an
  opaque `Syntax error at symbol "{"`. A relational-algebra expression renders
  as `\mathrm{Join}(…)` etc. — not Z — so it belongs at top level, where it
  renders as display math; the error names the offending line and directs the
  user there. Enforced at every site where an expression enters a fuzz-checked
  box, and presented as a clean `Error:` line by both the CLI and the
  interactive REPL. Inline math is unaffected — relational algebra written at
  top level still renders as display math as before. (#83)

## [2.0.0] - 2026-07-04

### Added

- **`extend` operator and two-argument aggregates** — Date's `EXTEND` for
  adding a per-tuple computed attribute, plus the two-argument aggregate
  `Agg(rel, attr)` (e.g. `Sum(payments, amountPaid)`) for summarising a
  relation-valued attribute produced by `group ({…} as rva)`.
  `R extend (Sum(payments, amountPaid) as total)` renders
  `R \mathop{\mathrm{Extend}}(\mathrm{Sum}(payments, amountPaid)~\mathrm{as}~total)`.
  The single-argument aggregate form is unchanged. Relational-algebra
  constructs (including `extend`) render as inline math and are not
  fuzz type-checked.

### Changed

- **`TEXT:` prose no longer auto-detects math (BREAKING)** — bare operators and
  keywords in `TEXT:` prose are no longer silently converted to math symbols.
  Previously the tool guessed whether `->`, `filter`, `forall`, `land`, etc. in
  running prose were mathematics; that heuristic was unbounded-ambiguous and
  frequently wrong (it mangled English, split expressions, and rendered
  predicate `P(x)` as the powerset `ℙx`). **Inline math is now explicit: wrap it
  in `$...$`.** Bare prose is escaped verbatim — "the filter operator" renders as
  those words, not the ↾ symbol. To migrate a document, wrap each genuine inline
  expression in `$...$` (whiteboard notation); inside a multi-token span use
  ASCII whiteboard (`$n elem N$`, `$n >= 2$`), not raw Unicode. Every bundled
  example has been migrated. This deletes ~1000 lines of regex heuristics from
  the generator (`text_pipeline.py`: 1670 → 542 lines). (Phase 2 of the TEXT
  inline-math refactor.)

- **Bare-symbol mode in `$...$`** — a `$...$` span containing exactly one known
  whiteboard token emits that symbol directly: `$|->$`→↦, `$forall$`→∀, `$->$`→→,
  `$o9$`→⨟, `$elem$`→∈, `$dom$`, `$subseteq$`, and the Unicode equivalents as a
  lone token (`$⊂$`, `$→$`, `$∈$`, …). Use it to name a symbol in prose without
  writing a full expression.

- **`$...$` in `TEXT:` is now strict whiteboard inline math** — its content is
  parsed by the real lexer/parser/generator (the same engine as `zed`/`axdef`
  blocks) and rendered inline, so `$forall x : X | p.a |-> p.b$` works with no
  LaTeX knowledge. A raw LaTeX command (a backslash immediately before a letter,
  e.g. `\forall`, `\geq`) inside `$...$` is now an error — write whiteboard
  (`$forall x : N | P$`, `$n >= 0$`) or put raw LaTeX in a `LATEX:` block; the
  set-difference operator `$A \ B$` is still valid. A block-level Z construct
  (`schema`/`axdef`/`gendef`/`given`/`::=`/`==`) inside `$...$` is likewise an
  error. Each surfaces as a clean CLI error naming the source line and span, not
  a traceback. (Phase 1 of the TEXT inline-math refactor; bare-prose
  auto-detection was removed in Phase 2 — see the BREAKING entry above.)

### Security

- **`\`, `{`, `}` in `TEXT:` prose are now escaped** (`\` → `\textbackslash{}`).
  Undelimited prose previously passed a backslash through to LaTeX verbatim, so a
  `TEXT:` line containing `\input{...}` or `\write18{...}` could execute during
  compilation. Prose is now escape-only; such text renders as literal glyphs.
  Closes GitHub issue #79.

- **`** **` solutions now render `\subsection*`** — previously `\section*`.
  This is one heading level smaller. Solutions now nest under sections in
  the table of contents instead of colliding with them.

- **`(a)` parts now render `\subsubsection*`** — previously `\subsection*`.
  One heading level smaller. Parts now nest under solutions in the table
  of contents.

- **`=== ===` sections now appear in the TOC** — previously sections were
  invisible to the table of contents. `\section*` entries are now added
  via `\addcontentsline` when a `CONTENTS:` directive is present.

- **`CONTENTS:` depth semantics revised** — bare `CONTENTS:` now means
  depth 2 (sections + solutions). Explicit depth keywords:
  - `CONTENTS: 1` — sections only
  - `CONTENTS: 2` — sections and solutions
  - `CONTENTS: 3` — sections, solutions, and parts
  - `CONTENTS: full` — all three levels (depth 3); previously meant depth 2
  - `CONTENTS: all` — all three levels (depth 3)

  Depth is driven by a single effective depth that sets both
  `\setcounter{tocdepth}` and which `\addcontentsline` calls are emitted,
  so the printed TOC and the written entries always agree.

- **`--toc-parts` is now a depth override** — forces parts into the TOC
  at depth 3 regardless of the `CONTENTS:` keyword in the source file.
  Previously it was the only way to get parts in the TOC at all.

### Fixed

- **`setminus` word form** — `A setminus B` rendered as function application
  `A(setminus)(B)` instead of `A \setminus B`, even though the reference card
  documents the word form. The word is now registered as a keyword (alongside
  `union`/`intersect`), with the operator's precedence and generator mapping
  matching the `\` symbol form.

- **Relational-algebra names referenced in Z set operators** — an abbreviation
  such as `Combined == RJoin union S`, where `RJoin` is defined by a
  relational-algebra expression (`RJoin == S join U`), routed into a fuzz `zed`
  block and failed with `Identifier RJoin is not declared` (RA names are never
  declared to fuzz). RA "taint" now propagates by reference: a set-op line that
  references an RA-defined name renders as unboxed inline math — like the RA
  definition itself — instead of a broken checked block. Plain Z set operations
  over declared sets are unaffected (still fuzz-checked). See
  `docs/guides/FUZZ_VS_STD_LATEX.md`.

- **Predicate/proposition `P` rendered as powerset ℙ in proof examples** — the
  lexer reserves single-letter `P` (and `P1`, `F`, `F1`) as the powerset/finset
  shorthand, so `P`/`Q` used as proposition metavariables in the
  `infrule_modus_ponens` and `shows_operator` examples typeset as ℙ. Those two
  examples now use lowercase `p`/`q`/`r` propositions.

- **Field selection rejected as an operand of set/relation operators** — a
  tight selection like `p.amount` parsed as an operand of `=` and `+` but not
  of `union`, `cross`, `intersect`, `setminus`, `*`, the maplet `|->`, `<->`,
  the domain/range restrictions, or `o9`. So `p.paymentId |-> p.amount` failed
  to parse while `x |-> y` worked. Selection binds tighter than every infix
  operator (Z RM §3.16), so the parser now accepts a selection before all of
  them. Maplets with selection operands (`{ p : T | ... . p.a |-> p.b }`) now
  parse and render.

- **`UnicodeDecodeError` when compiling documents with non-UTF-8 output** —
  `compile.py` ran latexmk/pdflatex/tex-fmt with `text=True` and no
  `errors=` handler, so a non-UTF-8 byte in the tool's captured output
  (e.g. `0xa7`/`§` echoed by latexmk) crashed the CLI with an uncaught
  traceback even though the PDF compiled. All three subprocess calls now
  pass `errors="replace"`, matching the log-file reads that already used it.

- **Relational-calculus examples used non-Z string literals** —
  `relational_calculus` and `multi_decl_demo` compared attributes to quoted
  strings (`'Jazz'`, `'Ali'`, `'Centre Court'`), which fuzz rejected with a
  syntax error on the backtick (Z has no string literals). Each value is
  now declared as a constant of its given set via `axdef` (e.g.
  `axdef Jazz : GenreName end`) and used unquoted. Both examples now
  type-check.

- **Multi-line set comprehensions in Z paragraphs** — multi-line set
  comprehensions and comprehension abbreviations inside fuzz Z paragraphs now
  emit `\\` line breaks with `\t1` indentation instead of `\begin{array}`,
  which fuzz rejected ("Identifier \\begin is not declared"); the array
  wrapper is retained only for inline-math display.

- **Nested set comprehensions** — a set comprehension inside a predicate or
  characteristic expression no longer breaks the enclosing comprehension's
  bullet separator; the inner comprehension is now parsed in the scope of all
  enclosing schema-text variables.

- **Spurious line break after a single-line `group`** — a `group (…)`
  expression ending a line emitted a stray `\\` (and `\quad`) into the
  inline math, because the parser treated the end-of-line newline as a
  continuation. A bare newline now counts as a continuation only when a
  chaining relational operator (`join`, `div`, `cross`, `group`,
  `ungroup`) follows on the next line; an explicit trailing `\` still
  forces the break.

## [1.6.3] - 2026-05-29

### Added

- **Dual-emit fuzz validation for set comprehensions** — set
  comprehensions with binding characteristic expressions (`{| a == e1 |}`)
  are now fuzz-validated via a hidden copy that converts bindings to
  tuples.  Standalone set comprehensions (not wrapped in abbreviations)
  are also validated via synthetic abbreviations (`zS_1`, `zS_2`, ...).
  Previously, both cases bypassed fuzz entirely.

## [1.6.2] - 2026-05-27

### Fixed

- **`F`/`P` as abbreviation names** — `F == expr` and `P == expr`
  no longer fail; the parser now recognizes `FINSET`/`POWER` tokens
  followed by `==` as abbreviation definitions.
- **Paren-free `sigma` and `pi`** — `sigma[p]R` and `pi[a,b]R`
  now parse without requiring parentheses around the relation.
- **Rename on compound expressions** — `(S join T)[a/x]` and
  `sigma[p](R)[a/x]` now parse as relation renames.
- **Better error for unspaced `>` `<` in `sigma[...]`** — error
  message now suggests adding spaces instead of the cryptic
  "Expected ']' after sigma predicate".

## [1.6.1] - 2026-05-27

### Fixed

- **PK dual-emit compilation failure** — `\savebox` (which creates an
  `\hbox`) broke fuzz.sty's `\halign` inside the schema environment.
  Reverted to `\setbox0=\vbox{%}` which provides the correct context
  for alignment-based environments.

## [1.6.0] - 2026-05-27

### Changed

- **PK fields rendered with underline** — primary-key attributes
  in schemas now render as `\underline{field}` inside the schema
  box, matching conventional textbook format.  Uses a dual-emit
  technique: fuzz type-checks a hidden plain copy; pdflatex renders
  a `schemapk` copy with underlines.  The old
  `\mathrm{PK}(Name) = \{...\}` line below the box is removed.

## [1.5.0] - 2026-05-26

### Added

- **WYSIWYG line breaks in set comprehensions** — source-level line
  breaks after `|` and `.` separators now render as `\\` inside an
  `array` environment, matching the quantifier line-break behaviour.
- **GOTCHAS.md** — known rough edges and workarounds, linked from
  README.  Five entries: abbreviation-chain routing, reserved
  single-letter identifiers, fuzz vs relational algebra, dot-separator
  disambiguation (now fixed), rename on compound expressions.

### Fixed

- **Dot-separator disambiguation** — the parser now uses whitespace
  to distinguish the bullet separator (`. expr`) from field access
  (`s.x`).  Previously `{ c : C | ... . c.field }` consumed `c` as
  a field access on the bullet dot, producing a parse error.

## [1.4.0] - 2026-05-25

### Added

- **Multiple predicates in `zed` blocks** — `zed...end` now accepts
  any number of predicate expressions, separated by `\also` in the
  LaTeX output.  Previously only one expression was allowed per
  block; a second `forall` on the next line raised a parser error.
- **`make refactor-diff`** — byte-for-byte regression gate that
  compares `.tex` output against an arbitrary git ref (default
  `main`) over a 190-input corpus (`examples/` + `tests/bugs/`).
  See `scripts/refactor_diff.py` and `scripts/refactor_diff_vs_ref.sh`.

### Changed

- **Family-line split of `latex_gen.py` and `parser.py`.**  Behaviour
  is unchanged: every `.tex` output across the
  `examples/` + `tests/bugs/` corpus is byte-identical against the
  pre-refactor baseline (190 / 190).
  - `src/txt2tex/latex_gen.py`: 6,864 → 598 lines (91.3% reduction).
    Handlers now live under `src/txt2tex/codegen/` in 11 mixin
    files grouped by construct family (paragraphs, schemas, proofs,
    algebra, expressions, types, bindings, text-blocks, text
    pipeline, overflow, fuzz-routing, paren-policy).
  - `src/txt2tex/parser.py`: 6,367 → 846 lines (86.7% reduction).
    Rules now live under `src/txt2tex/parser_pkg/` in 9 mixin files
    (paragraphs, schemas, proofs, algebra, expressions, types,
    text-blocks, lexer-state, errors) plus a `_base.py` type-shape
    declaration.
- **FK example rewritten** — `examples/14_relational_databases/foreign_keys.txt`
  replaced the semantically-vacuous `elem FK` binding pattern with
  proper Z predicates (`forall`/`exists` and `pi`/`subset`) that
  express referential integrity correctly.

## [1.3.1] - 2026-05-24

### Added

- **`--version` / `-V` CLI flag** (#46) — prints `txt2tex <version>` using
  the package `__version__` constant.  Useful when debugging install or
  cache issues to confirm which version is actually loaded.

## [1.3.0] - 2026-05-24

### Added

- **Relation rename `R[NEW/OLD]`** — Z RM §3.11 postfix renaming syntax.
  `R[new/old]` is recognised inside relational contexts (sigma/pi args,
  join/div right operands). Compound bases parenthesised automatically:
  `(pi[x](R))[b/a]`. Emits as literal pass-through; engine routes through
  inline math so fuzz never sees `/`. Multiple pairs comma-separated.
  See `docs/DESIGN.md § ADR: Relation Rename`.

- **Schema-text quantification** — `exists Delta S | P`, `exists Xi S | P`,
  `exists S | P` and `exists S' | P`, and the same forms for `forall` and
  `exists1` (Z RM §3.10).  The engine emits the binding literally and lets
  fuzz expand the schema invariant.  See `docs/DESIGN.md § ADR:
  Schema-text Quantification`.

- New example: `examples/14_relational_databases/normalisation.txt`
  walks through functional dependencies and 1NF→3NF decomposition
  on a generic employee/project/department relation.
- `make complexity-report` and `make complexity-history` — radon /
  lizard / pydeps / wily snapshot; outputs committed at
  `docs/complexity-report.{md,json}`.
- `make help` (now the default `make` target) lists every Makefile
  target by category.

### Migration Notes (Prior-Release Users)

This section summarises what to expect when upgrading. Most `.txt`
files compile unchanged; output LaTeX may differ visually.

**Parse-time changes — one new error to know about:**

- Reserved Z operator names (`id`, `dom`, `ran`, `inv`, `comp`, `mod`,
  `bigcup`, `bigcap`, `filter`) used as a declaration variable name in
  a `schema`, `axdef`, or `gendef` body now raise a clear
  `ParserError`. Previously the parser silently accepted them and the
  generator emitted the operator symbol (`\id`, `\dom`, …), producing
  fuzz-rejected output. If your `.txt` used `id : T` as a schema
  field, rename to `id1`, `idVal`, `myId`, etc.

**Rendering improvements — same input, better-looking or fuzz-cleaner output:**

| Construct | Before | After |
|---|---|---|
| Multi-decl `forall`/`exists`/`exists1` | `\forall x : T @ \forall y : U @ P` | `\forall x : T; y : U @ P` (Spivey) |
| Multi-decl `mu` | `(\mu x : T \| (\mu y : U \| ...))` (fuzz REJECTED) | `(\mu x : T; y : U \| ...)` (fuzz-clean) |
| Multi-decl `lambda` | nested + conditional paren-wrap | Spivey + unconditional paren-wrap in fuzz mode |
| Bindings | `\lblot name == e \rblot` (flush) | `\lblot~name == e~\rblot` (thin-spaced) |
| Relational algebra | `\sigma_p(R)`, `\pi_{A,B}(R)`, `\rho_{...}`, `\bowtie`, `\bowtie_p` | `\mathrm{Restrict}_p(R)`, `\mathrm{Project}_{A,B}(R)`, `R[NEW/OLD]` literal, `\mathrm{Join}(R,S)`, `\mathrm{Join}_p(R,S)` |

These are not breaking — your `.txt` parses the same; only the
rendered `.tex` differs. The Spivey-form, paren-wrap, dependent-domain,
and binding-spacing changes are strict improvements: same semantics
and fuzz now accepts several forms it previously rejected.
The relational-algebra keyword rendering is the one purely
stylistic change. Regenerate any `.tex` files produced by an earlier
version to pick up the new output.

**Strictly additive** (never affect existing `.txt` files):

- `LINEBREAK:` directive, `pk` annotation, Z bindings `{| ... |}`,
  schema renaming `S[a/b]`, horizontal schema definitions
  `Name defs Schema-Exp`, schema-calculus operators in `defs` RHS
  (`;`, `>>`, `hide`, `project`), GROUP/UNGROUP, multi-typed
  comprehensions with conjunction predicates over tuple projections,
  algebra WYSIWYG line breaks, dependent-domain detection,
  `B:` block (B-machine verbatim passthrough), GROUP aggregate form
  (`Count`, `Sum`, `Avg`, `Min`, `Max`, `Median` inside `group` RHS),
  multi-line `LATEX:` block form.

### Removed

- **`rho` keyword retired** — `rho[A as B](R)` prefix syntax removed.
  `rho` now lexes as a plain identifier. Migrate to `R[B/A]` (postfix
  bracket form, Z RM §3.11, NEW first / OLD second).  A top-level
  abbreviation `B == R[a/b]` now routes through inline math automatically;
  no `pi`-wrapping needed.  `\mathrm{Rename}` never appears in output
  from this version onward.
- **`bowtie` keyword renamed to `join`** — `R bowtie S` no longer
  parses. Migrate to `R join S` (natural join) or `R join [p] S`
  (theta-join).  The `\bowtie` / `\otimes` emissions are gone; natural
  join now emits `\mathrm{Join}(R, S)`.

### Changed

- Project operator renders as `\mathrm{Project}_{A,B}(R)` instead of
  `\mathrm{Project}\{A,B\}(R)`, matching the conventional database-textbook
  (Date) subscript form.  Source syntax `pi[A,B](R)` unchanged.
- `qa_check.sh` / `qa_check_all.sh`: scope tightened to `examples/`
  only. The
  bare-keyword check (`forall`, `emptyset`, etc.) now scopes to math
  environments only, eliminating false positives in section headers
  and prose. 150/150 example PDFs pass.
- Refreshed `examples/README.md` index to catalogue every example
  in the directory.
- `free_vars.expr_free_vars` now raises `NotImplementedError` on
  `Binding` nodes instead of silently returning an incomplete result
  (djb INFO finding).

### Fixed

- **Regression from the `B:` block: bare `B` identifier could not be decorated.**
  The `B:` block keyword added `"B"` to the lexer's RESERVED_WORDS,
  which then caused declarations like `B! : P BookingId` to
  raise `Cannot decorate reserved keyword 'B'`.  The lexer's B-block
  trigger is the `B:` *sequence* (already a literal string comparison),
  not the reserved-words set, so removing `"B"` from RESERVED_WORDS is
  safe — `B:` at line start still opens a block; bare `B` is once
  again a usable identifier with the full `' ? !` decoration set.
  Adds 4 regression tests covering both behaviours.

- **Multi-line LaTeX listings rendered double-spaced
  and de-indented when written with consecutive single-line `LATEX:`
  directives.**  Each `LATEX:` line became its own paragraph and leading
  whitespace was stripped, so multi-line listings came out wrong.  Fixed
  by the new `LATEX:` block form (`LATEX:\n...body...\nEND`): the body
  is slurped verbatim, emitted directly to `.tex` output with no
  escaping, no environment wrapper, and no paragraph breaks between lines.

- **Set-comprehension parser rejects a natural newline or `\`
  continuation after `|` and after `;` in the binding-prefix.**
  `{ a : Album; r : Artist; t : Track |\n  a.artist = r.name ... }` raised
  `Expected identifier, number, '(', '{', '{|', '⟨', or lambda, got NEWLINE`.
  Fix: inserted the same CONTINUATION/NEWLINE skip block at both post-`|` and
  post-`;` sites in `_parse_set_comprehension_from_brace`, completing the
  line-break parity with quantifier prefixes. Adds 6 regression tests
  covering single, double, and triple-binding forms plus the `\` continuation.

- **Parser rejects a natural newline or `\` continuation
  immediately after `;` in a semicolon-chained quantifier prefix.**
  `forall a : Album; r : Artist;\n  t : Track | body` raised
  `Expected variable name after ';' in quantifier`. Fix: inserted newline-skip
  logic at the top of `_parse_quantifier_continuation`, mirroring the post-`|`
  handling. Both call-sites flow through the helper,
  so all `;`-chained quantifiers now accept newlines at every `;` position.

- **Generator strips grouping parentheses around nested
  prefix-operator applications, causing fuzz syntax errors.**
  `seq (P X)` emitted `\seq~\power X` (fuzz: "Syntax error at \power");
  `ran (bigcup (ran s))` emitted `\ran \bigcup (\ran s)` (fuzz mis-parsed
  as `(\ran \bigcup)(\ran s)`).  Z RM §3.7 requires prefix-generic operators
  to take an atomic Expression0 (identifier, `(...)`, `{...}`) as their
  immediate right operand; a nested prefix application is not atomic.
  Fix: (1) add `UnaryOp` to the `isinstance` check in `_generate_function_app`
  so special-function calls (`seq`, `P`, `F`, …) wrap a `UnaryOp` argument;
  (2) generalise the `_generate_unary_op` wrapping rule from bigcup/bigcap-only
  to all `_FUZZ_FUNCTION_LIKE_UNARY` operators as outer, covering `ran`, `dom`,
  `inv`, `id`, `P`, `P1`, `F`, `F1`, `bigcup`, `bigcap`.

- **Abbreviation `Name == <relational-algebra-expr>`
  routed through `\begin{zed}` instead of inline math.**  Surfaced
  while verifying the GROUP aggregate forms.  The
  abbreviation generator routes `Name == E` through `\begin{zed}` for
  pure-Z `E` and through `\noindent $Name == E$` for relational `E`.
  The detector `_RA_EXPRESSION_TYPES` was missing the new
  `GroupAggregate` AST variant added with the GROUP aggregate form, so the new aggregate
  form fell through to the zed path and fuzz rejected the rendered
  `\mathrm{Group}(\mathrm{Count}(x)~\mathrm{as}~t)` body.  One-line
  fix: add `GroupAggregate` to the detector tuple.  Affected the
  new aggregate form only; the pre-existing regroup form
  (`R group ({attrs} as alias)`) was correctly classified.

  Before: `A == R group (Count(x) as t)` produced
  `\begin{zed} A == R \mathrm{Group}(...) \end{zed}` — fuzz error
  `Identifier \mathrm is not declared`.
  After: `\noindent $A == R \mathrm{Group}(...)$` — fuzz accepts.

- **Section heading text padded with inter-character whitespace.**
  `=== Foreign-key constraints ===` previously emitted `Foreign - key constraints`
  because `-` was lexed as a MINUS token and re-joined with spaces. The lexer now
  captures the raw heading text verbatim between the two `===` markers; a new
  `_escape_latex_text` helper in `latex_gen.py` escapes only LaTeX-unsafe characters
  (`& % $ # _ { } \ ~ ^`) without adding any whitespace around punctuation.

  Before:

  ```text
  === Foreign-key constraints ===
  ```

  rendered as `Foreign - key constraints`. After: renders as
  `Foreign-key constraints`.

- **Consecutive `TEXT:` directives emit as separate paragraphs.**
  Two or more adjacent `TEXT:` lines (no blank line between them) now coalesce
  into a single `\noindent` paragraph. A blank line between `TEXT:` directives
  still starts a new paragraph.

  Before:

  ```text
  TEXT: First sentence.
  TEXT: Second sentence.
  TEXT: Third sentence.
  ```

  emitted three `\noindent ... \par \bigskip` paragraphs. After: emits one
  paragraph `First sentence. Second sentence. Third sentence.`

- **Part-label parser too aggressive.**
  The parser promoted any `(word)` at the start of a TEXT token to a `Part` AST
  node, including `(underlined)`, `(continued)`, and other parenthetical prose.
  The rule is now restricted to short structural labels only: single letter
  `(a)-(z)`, single digit `(1)-(9)`, or a short Roman numeral `(i)-(x)`.
  Arbitrary parenthesised words are treated as prose.

- **Bare English keywords silently rewritten to math
  glyphs in TEXT prose.**  Words like `exists`, `forall`, `exists1`, `emptyset`,
  `group`, `union` in TEXT blocks were automatically converted to `$\exists$`,
  `$\forall$`, etc., rewriting natural English sentences. Math substitution in
  TEXT prose is now opt-in: use `$\exists$`, `$\forall$`, etc. explicitly when
  you want the math glyph. Bare English words pass through unchanged.

- **`lnot` of non-atomic predicate rejected by fuzz** (jms ruling
  2026-05-22). Previously, `lnot (exists1 s | P)` produced fuzz-rejected
  LaTeX (`\lnot \exists_1 s @ P` → fuzz error
  `Opening parenthesis expected at symbol \exists_1`). It now produces
  fuzz-clean output automatically: `\lnot (\exists_1 s @ P)`. **No change
  to your `.txt` input is needed** — write `lnot (...)` as you would on a
  whiteboard and txt2tex inserts the parens fuzz requires. Z RM §3.8.1
  permits the bare form, but fuzz's parser is stricter: the operand of
  `\lnot` must be an atomic predicate (identifier, constant, relation
  application, or already-parenthesised form). The generator now wraps
  quantifiers, binary connectives, lambdas, and all other non-atomic
  operands. Atomic operands (`lnot true`, `lnot p`) are emitted bare.
  New helper `_is_atomic_predicate` in `latex_gen.py` encodes the
  five-category jms ruling. Eight new tests in
  `tests/test_lnot_paren.py` cover all cases.

- **Bug 4 — PROOF rule-label typography** (m-2026-05-21-010). Rule labels
  inside `[...]` brackets in PROOF blocks now render with uniform tight
  typography regardless of form. Previously, labels without a discharge
  number fell through to the fallback path: `[false-intro]` produced
  `\mbox{false}-\mbox{intro}` (bare `-` in math mode renders as a spaced
  binary minus), and `[=> elim]` produced `\Rightarrow \mbox{elim}` (no
  hyphen at all). A new pattern 3 in `_format_justification_label` matches
  `<op>[\s-]+(intro|elim)$` and emits the same tight
  `{op_latex}\textrm{-{rule_name}}` form used by the discharge and subscript
  patterns. All four repro cases now produce correct output:
  `false\textrm{-intro}`, `\Rightarrow\textrm{-elim}`,
  `\land\textrm{-intro}`, `\lnot\textrm{-elim}`.

- **Dependent-domain detection in Spivey-form quantifier collapse** (commit
  `92823b7`). `_collect_quantifier_chain` and `_collect_lambda_chain`
  previously collapsed all same-quantifier chains into a single Spivey schema
  text regardless of whether later declarations' domains referenced earlier-bound
  names. Fuzz parallel-binds co-declarations (Z RM §3.5), so such output was
  rejected. A new module `src/txt2tex/free_vars.py` provides
  `expr_free_vars(expr) → frozenset[str]`; the chain helpers use it to stop
  collapse at the first dependency, emit the independent prefix in Spivey form,
  and recurse on the tail (Z RM §3.9 split identity). Set comprehensions with
  dependent extra declarations now raise a clear `ValueError` (Z RM §3.10 has
  no split identity). 11 xfails in `tests/test_spivey_dependent_domain.py`
  flipped to PASS.

  Before (fuzz-rejected — `y`'s domain references `x` in the same schema text):

  ```text
  forall x : N; y : 1..x . y <= x
  ```

  ```latex
  \forall x : \nat; y : 1 \upto x @ y \leq x   % fuzz rejects
  ```

  After (fuzz-clean — nested form for the dependent declaration):

  ```latex
  \forall x : \nat @ \forall y : 1 \upto x @ y \leq x
  ```

- **Natural newline and `\` continuation after `|` in semicolon-chained
  quantifier bindings.** `_parse_quantifier_continuation` now honours an
  explicit `\` continuation or a bare WYSIWYG newline immediately after `|`,
  mirroring the logic already present in `_parse_quantifier` for single-binding
  quantifiers. Previously, `forall x : T; y : U; z : V | body` with a newline
  after `|` silently collapsed to a single line; the single-binding form
  `forall x : T | body` already worked. The fix applies to all four quantifier
  types (`forall`, `exists`, `exists1`, `mu`). The bullet (`.`) separator in
  constraint-plus-body form was already handled by the continuation path.

  Before, the chained form silently dropped the newline and emitted the
  whole quantifier on one line. Now:

  ```text
  forall a : Album; r : Artist; t : Track |
    (t.album = a.title land a.artist = r.name) => (r.founded <= a.year)
  ```

  ```latex
  \forall a : Album; r : Artist; t : Track @ \\
  \t1 (t.album = a.title \land a.artist = r.name) \implies (r.founded \leq a.year)
  ```

- **Multi-decl comprehension/quantifier parser bugs** (commits `20a6daa`, follow-on
  residual fix, and `fix(parser): add SEMICOLON/PIPE branches to _parse_lambda`).
  Three interrelated bugs prevented multi-typed relational-calculus expressions from being
  written natively without LaTeX escape:

  - The `is_bullet_indicator` heuristic (45 lines, `_parse_postfix` lines 3637–3681)
    conflated field-projection PERIOD (`s.x`) with the comprehension bullet separator
    (`. E` in `{ a : Album | P . E }`). Deletion lets `safe_followers` handle
    termination correctly; bullet detection remains the outer parser's responsibility.
  - Two residual disambiguation bugs: chained `TupleProjection` inside `mu` greedily
    consumed the bullet PERIOD; the RBRACE-separator heuristic swallowed RHS
    projections in comparison expressions. Both fixed with targeted flags.
  - `_parse_lambda` lacked SEMICOLON/PIPE branches; multi-decl lambda now delegates
    to `_parse_quantifier_continuation`, producing nested `Quantifier(quantifier="lambda")`
    nodes. `latex_gen.py` QUANTIFIERS dict gains `"lambda": r"\lambda"`.

  All 13 tests in `tests/test_multi_decl_predicate_chain.py` pass. Before this fix:

  ```text
  { t : Track; a : Album | t.album = a.title land t.length > 500 . (t, a) }
  ```

  raised a parser error. After:

  ```latex
  \{~ t : Track ; a : Album | t.album = a.title \land t.length > 500 @ (t, a) ~\}
  ```

  Multi-typed comprehensions, multi-decl `forall`/`exists`/`mu`/`lambda`, and
  conjunction predicates over tuple projections all now work. See `DESIGN.md` ADR
  for the open question on multi-decl lambda LaTeX form (nested vs Spivey canonical).

### Breaking Changes

Source-syntax breaks only. Visual rendering changes are listed under
**Changed (rendering)** below.

- **Reserved Z operator names rejected in declaration positions** (commit
  `7fb6567` and the parser change folded into it). `id`, `dom`, `ran`,
  `inv`, `comp`, `mod`, `bigcup`, `bigcap`, `filter` used as declaration
  variable names in `schema`, `axdef`, or `gendef` now raise
  `ParserError` with a clear message. Previously parsed silently and
  emitted broken LaTeX. Migration: rename the field (`id` → `id1`,
  `idVal`, etc.).

(Notes: `:=` and `relvars` are documented as removed below but were
added *and* removed within this branch's development; they never
reached the prior release, so they are not user-visible breaks.)

### Changed (rendering)

The source syntax is unchanged for everything below — same `.txt`
parses the same. Only the rendered LaTeX differs. Regenerate any
`.tex` produced by an earlier version to pick up the new output.

- **Natural-join emission `\bowtie` → `\otimes`.** Source `R bowtie S`
  now renders as `R \otimes S`. Theta-join `R bowtie [p] S` was
  similarly `\bowtie_p`; see entry below.

- **Relational algebra renders in keyword form.**
  `sigma[p](R)` now emits `\mathrm{Restrict}_{p}(R)` (previously
  `\sigma_p(R)`); `pi[A, B](R)` emits `\mathrm{Project}\{A, B\}(R)`
  (previously `\pi_{A,B}(R)`); `rho[A as B](R)` emits
  `\mathrm{Rename}_{A \to B}(R)` (previously `\rho_{A \to B}(R)`).

- **Theta-join function form.** `R bowtie [p] S` now emits
  `\mathrm{Join}_{p}(R, S)` (previously `R \otimes_{p} S`). Natural
  join without a predicate (`R bowtie S`) is unchanged: still
  `R \otimes S`.

- **Spivey-canonical multi-decl quantifiers** (commits `71ce521`,
  `92823b7`). Multi-decl `forall`/`exists`/`exists1`/`mu`/`lambda`
  chains now emit as one quantifier token with semicolon-separated
  SchemaText (`\forall x : T; y : U @ P`) instead of nested tokens
  (`\forall x : T @ \forall y : U @ P`). Matches Z RM §3.9 split
  identity. The previous nested form for multi-decl `mu` was actually
  fuzz-rejected; the new Spivey form is fuzz-clean — a strict
  improvement.

- **Lambda unconditional paren-wrap in fuzz mode** (commits `71ce521`,
  follow-on). Fuzz requires `(\lambda S @ E)` around every lambda.
  The generator previously wrapped only when `parent is not None`,
  which missed abbreviation RHS, set literals, sequence displays, and
  top-level zed predicates. Now unconditional in `use_fuzz=True`.
  Every lambda in the output gains surrounding parens — strict
  improvement; fuzz accepts cases it previously rejected.

- **`\div` operator surrounded by non-breaking spaces.** Source `R div S`
  previously emitted `R \div S`; it now emits `R~\div~S`. fuzz.sty renders
  `\div` as the sans-serif word "div" (not the ÷ glyph), and the default
  `\mathbin` spacing was too tight in dense binding-body contexts such as
  `numScripts(p) div numSessions(p)`. The `~` non-breaking spaces provide
  consistent visual separation without altering semantics. The line-break form
  similarly changed from `R \div \\\\ ...` to `R~\div~\\\\ ...`.

- **Z bindings thin-spaced inside brackets** (commit `1cd9761`).
  `{| name == e |}` previously emitted `\lblot name == e \rblot`
  (content flush against bracket symbols); now emits
  `\lblot~name == e~\rblot`.

### Added (engine + rendering)

- **GROUP aggregate form.** Six new aggregator keywords
  (`Count`, `Sum`, `Avg`, `Min`, `Max`, `Median`) are now accepted
  inside the RHS of a `group` expression, replacing the raw `LATEX:`
  workaround. Syntax: `R group (Count(attr) as alias)`. Multiple
  aggregators are comma-separated. The aggregate and regroup forms
  (`{attrs} as alias`) are mutually exclusive; mixing them is a parse
  error. The `as` keyword is now a reserved word (`TokenType.AS`).
  Each aggregator renders as
  `\mathrm{Aggregator}(attr)~\mathrm{as}~alias`.

- **`B:` block — B-machine verbatim passthrough.** A new block type for
  embedding Atelier-B / B-Method machine listings. The entire body is
  captured verbatim by the lexer (no Z-parser heuristics, no keyword
  conversion, no escaping) and emitted as `\begin{verbatim}…\end{verbatim}`.
  Indentation and blank lines inside the body are preserved exactly.
  The block is terminated by a column-0 `END` line, which is included in the
  emitted verbatim (it is the standard B-Method machine terminator, per
  Abrial, *The B-Book*, 1996). Multiple `B:` blocks per file are
  independent. A `B:` block without a matching `END` is a lexer error that
  cites the opener line. This is the **recommended way to embed B machines**
  in txt2tex documents — see `docs/guides/USER_GUIDE.md §B: - B-Machine
  Verbatim Block`.

- **Multi-line `LATEX:` block form** — `LATEX:` alone on a line opens a
  raw-LaTeX block whose body is slurped verbatim until a column-0 `END`.
  Preserves indentation and avoids the per-line paragraph breaks of the
  single-line `LATEX:` directive. Mirrors the `B:` block
  precedent. Token: `RAW_LATEX_BLOCK`; AST node: `RawLatexBlock`. The body
  is emitted directly to `.tex` output with NO escaping and NO environment
  wrapper — the user owns the raw LaTeX.

- WYSIWYG line-break support for algebra and set operators. Natural newline
  or explicit `\` continuation is now recognised after `join`, `cross`,
  `div`, `intersect`, `union`, `setminus`, `++`, `group`, and `ungroup`.
  In display position the broken chain wraps in `\begin{array}{l}...\end{array}`;
  inside a `where` predicate `\\` is emitted inline (same form as `land`/`lor`,
  fuzz type-checks cleanly). Example:

  ```text
  pi[title, artist, year](Album join
    Track join
    (pi[artist](sigma[genre = 'Jazz'](Album)))[id/artist])
  ```

  Note: a `\` continuation cannot follow `setminus` directly because `\` is
  also the `setminus` token; break *before* `setminus` instead.

- `pk` declaration prefix for primary-key underlining (Phase 2.1 revised).
  `pk attrname : Type` in a schema or axdef body sets `is_primary_key=True`
  on the `Declaration` AST node; the generator emits `\underline{attrname}`
  using the LaTeX kernel command (no fuzz.sty dependency).  Composite primary
  keys use two `pk` lines; comma-separated names share one `pk` line.  24 new
  tests in `tests/test_14_relational_databases/test_primary_keys.py`.
  New example `examples/14_relational_databases/primary_keys.txt`.

### Removed (within-branch churn — no impact on prior-release users)

- **`relvars` declaration paragraph**: added in Phase 2.1 (commit
  `4bb13d9`), replaced by the `pk` annotation in commit `d93e061`. Did
  not ship in any released version. No migration needed for prior-release
  users (`.txt` from a released version cannot use `relvars`).

- **`:=` assignment operator**: added in commit `f640074` (Phase 2.2),
  dropped in commit `0422bd4` in favour of the smart `==` abbreviation.
  Did not ship in any released version. No migration needed.

### Added (earlier releases)

- Schema calculus operators (Phase 3.2): Z RM §3.11 composition (`;`),
  piping (`>>`), hiding (`hide`), and projection (`project`) on the RHS of
  `defs` paragraphs.  Three new `TokenType` members: `PIPE_PIPE` (`>>`),
  `HIDE`, and `PROJECT`; `hide` and `project` added to `KEYWORD_TO_TOKEN` and
  `RESERVED_WORDS`.  `>>` lexed as `PIPE_PIPE` only when preceded by
  whitespace to avoid conflict with closing RANGLE in nested sequence literals.
  Four new frozen AST dataclasses: `SchemaCompose(left, right)`,
  `SchemaPipe(left, right)`, `SchemaHide(schema, names)`, and
  `SchemaProject(left, right)`, all added to the `Expr` union.  Parser flag
  `_in_schema_expr_context` gates the new precedence cascade
  (`_parse_schema_pipe` → `_parse_schema_compose` →
  `_parse_schema_project_hide`), which is entered only from
  `_parse_horiz_def_rhs`; `_parse_parenthesized_expr_or_tuple` respects the
  flag so that `(S ; T) hide (x)` works correctly.  SEMICOLON remains a
  declaration separator inside `axdef`, `schema`, and `gendef` bodies
  unchanged.  Generator methods emit `\semi`, `\pipe`, `\hide`, `\project`
  (defined in `fuzz.sty` lines 295–302; no preamble change needed).  34 new
  tests in `tests/test_15_schema_calculus/`; new examples in
  `examples/15_schema_calculus/`; tutorial `docs/tutorials/12_schema_calculus.md`
  added; `USER_GUIDE.md`, `MISSING_FEATURES.md`, and `DESIGN.md` (ADR)
  updated.

- GROUP / UNGROUP operators (Phase 4.1): Date's nested-relation operators.
  `R group ({A, B, ...} as alias)` bundles attributes into a relation-valued
  attribute; `R ungroup alias` flattens it back.  Both operators use
  `\mathop{\mathrm{GROUP}}` / `\mathop{\mathrm{UNGROUP}}` per jms round-2
  refinement — `\mathop{}` gives proper binary-operator spacing without
  requiring `amsmath` (LaTeX kernel only).  Two new `TokenType` members
  (`GROUP`, `UNGROUP`); both added to `KEYWORD_TO_TOKEN` and `RESERVED_WORDS`
  in the lexer.  Two new frozen dataclasses: `Group(relation, attrs, alias)`
  and `Ungroup(relation, alias)`, both added to the `Expr` union.  Parser
  extends `_parse_cross` to handle both forms; helper methods
  `_parse_group_rhs` and `_parse_ungroup_rhs` are extracted subparsers.
  Generator methods `_generate_group` and `_generate_ungroup` emit the
  `\mathop{\mathrm{...}}` form; attribute and alias names pass through
  `_emit_attr_name` for relvar wrapping.  28 new tests (lexer, parser,
  generator, 4 negative cases with message + line + column, acceptance probe,
  regression); new example `examples/14_relational_databases/group_ungroup.txt`;
  tutorial section added; `USER_GUIDE.md` updated; `DESIGN.md` ADR added.

- Schema renaming (Phase 3.1): `S[old/new, ...]` per Z RM §3.11.  Renders
  as `S[old/new, ...]` in math mode — literal brackets and slashes, no
  special macro.  Disambiguation from generic instantiation `S[X]` (Phase
  1.1) uses a depth-0 scan for `/` inside the brackets before committing:
  any `SLASH` at depth 0 triggers rename parsing; absence triggers generic
  parsing.  New `SLASH` token type; lexer falls through to it after the
  existing `/=` and `/in` checks.  New `SchemaRename(schema: Expr,
  pairs: list[tuple[str, str]])` AST node added to `ast_nodes.py` and the
  `Expr` union.  `_parse_schema_rename_or_generic` routine in parser
  replaces the old generic instantiation loop in `_parse_postfix`;
  `_parse_generic_instantiation` and `_parse_schema_rename` are extracted
  subparsers.  Decoration interaction: `S'[a/b]` renames the primed schema
  (Phase 0 lexer bakes decoration into the identifier token value — no
  extra handling required).  Decorated component names in pairs (`S[a'/b]`,
  `S[a/b']`) also work.  25 new tests (AST, disambiguation, decorated
  schema, decorated pair names, acceptance probe, generator, 5 negative
  cases with message + line + column); new example
  `examples/10_schemas/schema_rename.txt`; tutorial 09 "Schema Renaming"
  section added; `USER_GUIDE.md` updated; `DESIGN.md` ADR added.

- Z binding brackets (Phase 2.3): `{| label == expr, ... |}` per Z RM §3.7.
  Renders as `\lblot label == expr, \ldots \rblot`; macros are defined in both
  `fuzz.sty` (lines 275-276) and `zed-lbr.sty`/`zed-cm.sty` — no preamble
  change.  Two new token types: `LBIND` (`{|`) and `RBIND` (`|}`), both
  two-character; lexer inserts `{|` check before bare `{` and `|}` check
  before bare `|`, after all existing multi-char `|` prefixes.  New `Binding`
  AST node with `pairs: list[tuple[str, Expr]]`; added to `Expr` union.
  Parser dispatches at atom level; `==` reuses the `ABBREV` token
  (context-disambiguated by position inside `{| ... |}`).  Components are
  comma-separated per Z RM §3.7; semicolons raise a clear error.  Empty
  binding `{| |}` accepted.  Generator emits via `_emit_attr_name` so
  declared relvars receive `\mathrm{}` wrapping in both labels and values.
  `RBIND` added to `safe_followers` in `_parse_postfix` to allow field
  projections like `s.name` before `|}`.  Set comprehension extended to
  support `;`-separated variable-type pairs (`t : Track; a : Album`) for
  multi-typed set comprehension queries; `_parse_set_expression` skips leading newlines
  for multi-line comprehensions; closing `}` also skips newlines.  38 new
  tests (lexer, parser, generator, acceptance probes, negative cases,
  regression); new example `examples/14_relational_databases/bindings.txt`;
  Tutorial 11 extended with Z Binding Calculus section; `USER_GUIDE.md`
  binding subsection added; `DESIGN.md` ADR added.

- Relational algebra operators (Phase 2.2): `sigma[pred](R)` (restriction,
  `\sigma`), `pi[A, B](R)` (projection, `\pi`), `rho[A as B](R)` (renaming,
  `\rho`), `R bowtie S` (natural join, `\bowtie`), `R bowtie [p] S`
  (theta-join, `\bowtie_{p}`), `R div S` (division, `\div`), `T := R`
  (assignment, `\begin{zed}T := R\end{zed}`).  All use kernel LaTeX — no
  preamble change.  Relvar wrapping (`\mathrm{}`) fires correctly in all
  algebra contexts including subscripts and argument positions.  Six new AST
  nodes (`Restrict`, `Project`, `Rename`, `NaturalJoin`, `Divide`,
  `Assignment`); six new token types (`SIGMA`, `PI`, `RHO`, `BOWTIE`, `DIV`,
  `ASSIGN`); `:=` lexed before `::=` to avoid conflict; `bowtie` and `div`
  added to infix stop set.  69 new tests; new example
  `examples/14_relational_databases/algebra_basics.txt`; Tutorial 11 extended
  with Relational Algebra section; `USER_GUIDE.md` Relational Algebra subsection
  added; `DESIGN.md` ADR added.

- Relvar declaration paragraph (`relvars`) for relational database support (Phase 2.1).  `relvars Album, Artist, Track` declares relation
  variables; each declared name renders upright (`\mathrm{Name}`) wherever it
  appears as an identifier in a math context.  Attribute names (undeclared
  identifiers) stay italic (default math mode).  Decoration-outside rule:
  `Album'` → `\mathrm{Album}'`; subscripts: `Album_1` → `\mathrm{Album}_1`.
  Generator pre-walks the AST in O(N) to collect all `Relvars` items into
  `relvar_set: frozenset[str]`; each identifier emission is then an O(1)
  membership test.  New `RELVARS` token type, `Relvars` AST node, parser
  dispatch with full error handling (empty list, leading/trailing/double comma,
  missing comma).  `relvars` added to `KEYWORD_TO_TOKEN` and `RESERVED_WORDS`
  (decoration forbidden).  36 new tests; new example
  `examples/14_relational_databases/relvars_basic.txt`; Tutorial 11 added;
  `USER_GUIDE.md` "Relational Databases" section added.

- Horizontal schema definitions (`defs` keyword) per Z RM §3.8.
  `Name [generics]? defs RHS` produces `\begin{zed} Name \defs RHS \end{zed}`.
  Two RHS forms are supported:
  - Schema reference (plain, Delta-decorated, or Xi-decorated):
    `OpAlias defs Delta Counter` → `OpAlias \defs \Delta Counter`
  - Inline schema text `[ decl-list | pred-list ]`:
    `NatPair defs [ x, y : N | x < y ]`
  Generic type parameters on the LHS are written in square brackets:
  `StackAlias[X] defs GenStack[X]`.  Multiple predicates in the inline text
  are separated by `;` in the source and joined with `\land` in the output.
  The `\defs` macro is defined in `fuzz.sty` line 280 as `\widehat=` — no
  preamble addition is needed.  New `HorizDef` and `SchemaText` AST nodes;
  `DEFS` token type; `defs` in `RESERVED_WORDS` (decoration forbidden).
  41 new tests; new example `examples/10_schemas/horizontal_defs.txt`
  (round-trips through fuzz cleanly).  Tutorial section in
  `docs/tutorials/09_schemas.md` and `USER_GUIDE.md` subsection added.

- θ-expression (`theta` keyword) per Z RM §3.10.  `theta S` constructs the
  binding whose components are the in-scope variables matching schema S's
  signature.  Decorated forms such as `theta S'` and `theta Booking'` are
  supported.  The keyword lexes as `THETA`, decoration is forbidden
  (`theta'` raises `LexerError`), and the generator emits `\theta S` — the
  standard Greek letter, compatible with both `fuzz.sty` and `--zed` mode.
  New `Theta(expr)` AST node in `ast_nodes.py` (frozen dataclass).
  25 new tests; new example `examples/10_schemas/theta_binding.txt` (round-trips
  through fuzz cleanly).  Tutorial section and `USER_GUIDE.md` subsection added.

- Schema inclusion in `axdef`, `schema`, and `gendef` declaration lists; `Delta`
  and `Xi` shorthand per Z RM §3.7 and §5.2. Three forms are supported:
  - bare: `Counter` on its own line brings the schema's components into scope
  - `Delta Airline` — before/after state convention, emits `\Delta Airline`
  - `Xi Card` — read-only operation convention, emits `\Xi Card`
  Generic instantiation in inclusions (`Delta Stack[Int]`) is also supported.
  The parser disambiguates bare inclusions from typed declarations with a
  scan-ahead rule: if a colon appears before the next newline, the line is a
  typed declaration; otherwise it is a schema inclusion.  `count, limit : N`
  is unambiguously a typed declaration regardless of whether schema names
  `count` or `limit` exist.
- `DELTA` and `XI` token types added to `TokenType`; `Delta` and `Xi` keywords
  added to `KEYWORD_TO_TOKEN` and `RESERVED_WORDS` (decoration of these
  keywords is forbidden by lexer, matching Z RM intent).
- `SchemaInclusion` AST node in `ast_nodes.py` with `name`, `decoration`, and
  `generics` fields.
- Two new examples in `examples/10_schemas/`: `delta_xi_inclusion.txt` (Δ/Ξ
  airline booking probe) and `schema_as_predicate.txt` (schema conjunction).
  Both round-trip through fuzz cleanly.
- `examples/Makefile` now includes `10_schemas` as a named target with short
  alias `10`.
- New tutorial section "Schema Inclusion and Δ/Ξ" in
  `docs/tutorials/09_schemas.md`.
- New section "Schema Inclusion (Bare, Δ, Ξ)" in `docs/guides/USER_GUIDE.md`
  documenting all three forms, disambiguation rule, and schema-as-predicate.

- Identifier decoration (primes `'`, inputs `?`, outputs `!`) — Z RM §3.3
  trailing-suffix rule. The identifier lexer now consumes any run of `'`, `?`,
  `!` characters in any order after the alnum/underscore base (e.g., `count'`,
  `in?`, `out!`, `x?'`, `s''`). This is the foundational change for Z schema
  operation notation (before/after state, inputs, outputs).
- String literal lexeme — a single-quoted value (`'sunk'`, `'survived'`) is
  now tokenised as `STRING` and parsed as `StringLit`. The generator emits the
  Z-convention quoting: `` `value' `` in fuzz mode and `\text{`value'}` in
  standard LaTeX mode. This is the foundational change for relational database
  notation support.
- Comma-separated variable lists in schema, axdef, and gendef declaration
  blocks (`count, count' : N` declares two variables sharing one type).
- Two new getting-started examples: `decorated_identifiers.txt` (schema
  decoration probe) and `string_literals.txt` (string literal syntax).
- `examples/Makefile` now includes `00_getting_started` as a named target
  with the short alias `00`.

## [1.2.0] - 2026-04-14

### Added

- `EQUAL:` block for expression equality chains — steps joined by `=` instead
  of `⇔`. Use for natural-number, set, and sequence equational reasoning
  (e.g., induction base cases). The `connector` field on `ArgueChain` selects
  the connective: `"iff"` (default, `EQUIV:`/`ARGUE:`) or `"eq"` (`EQUAL:`).
- Parenthesisation policy implementation (ADR §4, five gaps closed):
  - Arithmetic operators (`+`, `-`, `*`, `mod`) in PRECEDENCE table
  - `UNARY_PRECEDENCE` dict as machine-readable policy for unary binding
  - Set-comprehension predicate now receives parent context; always-paren
    rules fire for nested quantifiers
  - Cross-product paren exemption documented with Z RM §2.5 citation
  - Parametrised precedence test matrix (2240 cases, self-maintaining)
- Phase 1 end-to-end regression suite (`make test-e2e`) — 141 examples
  under pytest-xdist with exact `.tex` fixture diffs
- Markdownlint adopted and wired into `make check`
- CLI help epilog distinguishing default/`--tex-only`/`-i`/`--check-env` modes
- Reference card (`docs/reference.pdf`) with proof examples
- Three getting-started examples (`examples/00_getting_started/`)
- Ethos agent team for development workflow (`.punt-labs/ethos/`)
- `py.typed` marker (PEP 561)
- `install.sh` for macOS and Linux

### Changed

- Migrated toolchain from hatch to uv
- Added Makefile with quality gate targets (`make check`, `make test`, etc.)
- Bumped minimum Python version from 3.10 to 3.12
- Updated CI workflow to use uv via `astral-sh/setup-uv`

### Removed

- HTML export with KaTeX rendering (`--html`, `--validate` flags)
- Bibliography parser (`bib_parser.py`) — only used by KaTeX export
- 19 development-era cruft files from `examples/`

### Fixed

- `o9` (forward composition) now emits `\semi` instead of `\circ` — all nine
  emission sites updated. `comp` (backward, `\comp`) was already correct.
- Broken tutorial navigation links (relative paths inside `docs/tutorials/`)
- Stale filenames in `examples/README.md`
- Wrong tutorial cross-references in two example category READMEs

## [1.1.0] - 2025-12-01

### Added

- Interactive REPL mode for live conversion
- HTML export with KaTeX rendering (two-pass generation for TOC, citations, bibliography)
- WYSIWYG line break support after bullet separator
- PDF metadata via hypersetup
- Developer workflow guide
- Branch protection support files

### Fixed

- Bullet separator continuation and operator precedence
- Spacing around operators in justifications
- latexmk `-gg` flag for consistent bibliography generation
- tex-fmt integrated into CLI (removed txt2pdf.sh)

## [1.0.0] - 2025-11-29

### Added

- Lexer, parser, and LaTeX generator architecture
- Z notation support: schemas, axdefs, gendefs, free types, abbreviations
- Proof tree rendering with natural deduction
- Truth tables, equivalence chains, ARGUE blocks
- Set comprehensions, relations, functions, sequences, bags
- Quantifiers (forall, exists, exists1, mu, lambda)
- Conditional expressions (if/then/else/otherwise)
- fuzz typechecking integration
- latexmk for multi-pass compilation
- Overflow warning system for wide content
- 141 working examples across 13 categories
- Comprehensive test suite (1300+ tests)
- CI with ruff, mypy, pyright, pytest
- PyPI publishing as `txt2tex`

## [0.9] - 2025-11-23

### Added

- Complexity metrics with radon and xenon
- Regression tests for section headers with prose-starter words
- USER_GUIDE examples (61 working examples)

### Changed

- Relocated test files into topic-based directories
- Tightened linting standards (S, BLE, A, ARG, ERA, PIE, RET, RSE, PERF, PTH, ISC, FBT, C90, PT, SLF)
- Decomposed `_process_inline_math` into 11 pipeline stages

## [0.8] - 2025-10-30

Initial tagged release with core parsing and LaTeX generation for propositional logic, predicate logic, sets, and basic Z notation.
