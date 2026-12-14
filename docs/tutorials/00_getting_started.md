# Tutorial 0: Getting Started with txt2tex

Welcome to txt2tex! This tutorial will get you up and running with your first formal specification document.

## What is txt2tex?

txt2tex is a tool that converts whiteboard-style mathematical notation into beautiful LaTeX documents. It allows you to write formal specifications naturally, as you would on a whiteboard, and automatically generates typeset PDF output.

**Key features:**

- Write math notation naturally (forall, =>, land, lor, etc.)
- Automatic conversion to LaTeX
- Type checking with fuzz (optional but recommended)
- PDF generation in one command
- Support for Z notation formal methods

## Installation

### Prerequisites

1. **Python 3.13+** - The txt2tex tool is written in Python
2. **LaTeX distribution** - For PDF generation (TeX Live recommended)
3. **fuzz** (optional) - For Z notation type checking

### Installing txt2tex

```bash
# Clone the repository
cd /path/to/txt2tex

# Install dependencies
uv sync --group dev

# Verify installation
uv run txt2tex --help
```

## Your First Document

Let's create a simple document that demonstrates basic propositional logic.

### Step 1: Create a file

Create a new file called `my_first_spec.txt`:

```text
=== My First Specification ===

** Example 1: Simple Implication **

TEXT: If $p land q$ are both true, then $p$ is true.

(p land q) => p
```

### Step 2: Compile to PDF

```bash
txt2tex my_first_spec.txt
```

This command:

1. Converts your txt notation to LaTeX
2. Runs pdflatex/latexmk to generate a PDF
3. Cleans up temporary files

### Step 3: View the output

```bash
open my_first_spec.pdf
```

You'll see a nicely formatted PDF with:

- Section heading
- Explanatory text
- Mathematical formula with proper symbols (∧, ⇒)

## Understanding the Syntax

### Document Structure

**Section headers:** Use `===` to create sections

```text
=== Section Title ===
```

**Subsections:** Use `**` for subsection titles

```text
** Setup **
** Results **
```

### Text Blocks

**TEXT directive:** Add explanatory prose

```text
TEXT: This is a paragraph of explanation.
```

Features:

- Smart quote conversion ("quotes" becomes "quotes")
- Inline math operators (land, lor, =>, etc.)
- Proper paragraph spacing

**Note:** Arithmetic exponentiation (x^2) is not supported by fuzz. For relation iteration use R^n.

### Mathematical Notation

**Propositional operators:**

```text
p land q         →  p ∧ q
p lor q          →  p ∨ q
lnot p           →  ¬p
p => q           →  p ⇒ q
p <=> q          →  p ⇔ q
```

**Quantifiers:**

```text
forall x : N | x >= 0       →  ∀x : ℕ • x ≥ 0
exists y : Z | y < 0        →  ∃y : ℤ • y < 0
```

## Basic Workflow

### 1. Write in txt format

Write your specification using whiteboard-style notation.

### 2. Convert to PDF

```bash
txt2tex your_file.txt
```

### 3. Check for errors

If there are errors:

- Check the LaTeX log: `grep -i error your_file.log`
- Fix syntax issues in your txt file
- Recompile

### 4. Iterate

Edit your txt file and recompile until you're satisfied.

## Common Patterns

### Pattern 1: Statement and Proof

```text
** Conjunction elimination **

TEXT: Prove that $p land q$ implies $p$.

PROOF:
p [land elim 1]
  p land q [premise]
```

The conclusion `p` is written first; its single premise `p land q` is
indented below it. `land elim 1` is unary so no `::` markers are
needed. For multi-premise rules, see
**[Tutorial 4: Proof Trees](04_proof_trees.md)**.

### Pattern 2: Definition with Examples

```text
** Definition **

axdef
  square : N -> N
where
  forall n : N | square(n) = n * n
end

TEXT: For example, $square(3) = 9 land square(5) = 25$.
```

### Pattern 3: Truth Table

```text
** Truth Table for Land **

TRUTH TABLE:
p | q | p land q
T | T | T
T | F | F
F | T | F
F | F | F
```

## Example: Complete Document

Here's a complete document combining multiple features:

```text
=== Propositional Logic Basics ===

TEXT: This document demonstrates basic propositional logic operators.

** Example 1: Conjunction **

TEXT: The conjunction operator 'land' is true only when both operands are true.

p land q

TEXT: Truth table:

TRUTH TABLE:
p | q | p land q
T | T | T
T | F | F
F | T | F
F | F | F

** Example 2: Implication **

TEXT: Implication $p => q$ means "if $p$ then $q$".

PROOF:
q [=> elim]
  :: p [land elim 1]
    p land (p => q) [premise]
  :: p => q [land elim 2]
    p land (p => q) [premise]

TEXT: This proof shows modus ponens: from $p land (p => q)$, we conclude $q$.
The `=> elim` rule is binary, so its two premises each carry a `::`
marker. Each premise is itself derived by `land elim` from the shared
top assumption.
```

Save this as `basics.txt` and compile:

```bash
txt2tex basics.txt
open basics.pdf
```

## Tips for Beginners

1. **Start simple:** Begin with basic operators before complex notation
2. **Check examples:** Browse `examples/` directory for patterns
3. **Compile often:** Catch errors early by compiling frequently
4. **Read error messages:** LaTeX errors often point to the problem line
5. **Use TEXT blocks:** Explain your reasoning in prose
6. **Follow conventions:** Look at existing examples for style

## Common Mistakes

### Mistake 1: Missing end keyword

```text
❌ Wrong:
axdef
  x : N

✅ Correct:
axdef
  x : N
end
```

### Mistake 2: Incorrect operator spacing

```text
❌ Wrong:
p=>q

✅ Correct:
p => q
```

### Mistake 3: Forgetting TEXT prefix

```text
❌ Wrong:
This is explanatory text.

✅ Correct:
TEXT: This is explanatory text.
```

## Next Steps

Now that you can create and compile basic documents:

1. **Start with the smallest examples:** Browse `examples/00_getting_started/` — five runnable `.txt` files (`hello_world`, `first_proof`, `basic_z_notation`, `decorated_identifiers`, `string_literals`) that exercise the full pipeline.
2. **Explore examples:** Browse `examples/01_propositional_logic/`
3. **Try truth tables:** Practice with `examples/01_propositional_logic/truth_tables.txt`
4. **Learn proof trees:** See `examples/04_proof_trees/simple_proofs.txt`
5. **Read Tutorial 1:** Learn propositional logic in depth

### What You Can Write Next

Beyond the basics, txt2tex supports several additional block types — see the
[User Guide](../guides/USER_GUIDE.md) for full syntax:

- **`B:` block** — embed an Atelier-B / B-Method machine listing verbatim.
  The body is passed to `\begin{verbatim}…\end{verbatim}` unchanged.
  Terminated by a column-0 `END` line.
- **Multi-line `LATEX:` block** — `LATEX:` alone on a line opens a raw-LaTeX
  block whose body is slurped verbatim until a column-0 `END`.
  Indentation is preserved and no paragraph breaks are inserted between lines.
- **GROUP aggregate forms** — `Count`, `Sum`, `Avg`, `Min`, `Max`, and `Median`
  aggregator keywords inside a `group` RHS for scalar per-partition aggregation.

## Quick Reference

### Compilation Commands

```bash
# Full pipeline (txt → tex → pdf)
txt2tex file.txt

# LaTeX generation only
txt2tex file.txt --tex-only

# View PDF (macOS)
open file.pdf

# View PDF (Linux)
xdg-open file.pdf
```

### File Structure

```text
your_document.txt      # Your source file
your_document.tex      # Generated LaTeX (intermediate)
your_document.pdf      # Final PDF output
your_document.log      # LaTeX compilation log
```

### Getting Help

- **Examples:** `examples/` directory has 159 example files
- **User Guide:** `docs/guides/USER_GUIDE.md` - complete syntax reference
- **README:** Each example directory has a README
- **Missing Features:** `docs/guides/MISSING_FEATURES.md` - features not yet implemented

## Troubleshooting

### Problem: Command not found

**Solution:** Activate your Python 3.13+ virtual environment. On Windows,
follow the [manual installation instructions](../../README.md#manual-install).
On macOS or Linux, replace `python3.13` with your chosen interpreter.
If `.venv` already exists, use a new directory name in both commands:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install txt2tex
txt2tex file.txt
```

### Problem: LaTeX errors

**Solution:** Check the .log file:

```bash
grep -i error your_file.log
```

### Problem: Missing symbols

**Solution:** Ensure fuzz packages are installed and TEXINPUTS is set (handled automatically by `txt2tex`).

### Problem: Syntax errors

**Solution:** Compare your syntax with examples in the `examples/` directory.

## Identifier Decoration (`'`, `?`, `!`)

Z notation uses decorated identifiers to distinguish before-state, after-state, input, and output variables within a schema. The decoration characters are part of the identifier lexeme.

```text
schema StateOp
  count, count' : N
  in? : N
  out! : N
where
  count' = count + in?
  out! = count
end
```

A trailing `'` (prime) marks the after-state. A trailing `?` marks an input variable. A trailing `!` marks an output variable. Multiple primes (`s''`) and mixed suffixes (`x?'`) are all valid.

See `examples/00_getting_started/decorated_identifiers.txt` for a runnable example.

## String Literals

String literals represent concrete text values in Z expressions. Write them with single quotes in the source:

```text
mode = 'active'
```

The generator emits Z-convention quoting: `` `active' `` in fuzz mode, `\text{`active'}` in standard LaTeX mode.

Note: apostrophes in TEXT blocks (prose paragraphs) are not treated as string literals — `don't` and `won't` pass through unchanged.

See `examples/00_getting_started/string_literals.txt` for a runnable example.

## Summary

You've learned:

- How to install and run txt2tex
- Basic document structure (sections, TEXT blocks)
- Simple mathematical notation
- The compilation workflow
- Common patterns and mistakes
- Identifier decoration for Z state-based modelling
- String literal syntax

**Next Tutorial:** [Tutorial 1: Propositional Logic](01_propositional_logic.md)

Learn about boolean operators, truth tables, and logical equivalences.

---

**Questions?** Consult the [User Guide](../guides/USER_GUIDE.md) or explore the `examples/` directory.
