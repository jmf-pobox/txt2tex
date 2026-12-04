"""Lexer for txt2tex - converts text into tokens."""

from __future__ import annotations

from txt2tex.tokens import Token, TokenType

# Keyword to token type mapping for simple keywords.
# This replaces ~40 individual if-statements in _scan_identifier,
# reducing cyclomatic complexity significantly.
KEYWORD_TO_TOKEN: dict[str, TokenType] = {
    # Logical operators (LaTeX-style only)
    "land": TokenType.AND,
    "lor": TokenType.OR,
    "lnot": TokenType.NOT,
    # Quantifiers
    "forall": TokenType.FORALL,
    "exists1": TokenType.EXISTS1,
    "exists": TokenType.EXISTS,
    "mu": TokenType.MU,
    "lambda": TokenType.LAMBDA,
    # Set operators
    "notin": TokenType.NOTIN,
    "elem": TokenType.IN,
    "psubset": TokenType.PSUBSET,
    "union": TokenType.UNION,
    "intersect": TokenType.INTERSECT,
    "setminus": TokenType.SETMINUS,
    "cross": TokenType.CROSS,
    "bigcup": TokenType.BIGCUP,
    "bigcap": TokenType.BIGCAP,
    # Relational algebra operators (Phase 2.2)
    "sigma": TokenType.SIGMA,
    "pi": TokenType.PI,
    "join": TokenType.JOIN,
    "div": TokenType.DIV,
    # Nested-relation operators (Phase 4.1 / 4.3)
    "group": TokenType.GROUP,
    "ungroup": TokenType.UNGROUP,
    "extend": TokenType.EXTEND,
    # Aggregator keywords (Phase 4.2)
    "Count": TokenType.COUNT,
    "Sum": TokenType.SUM,
    "Avg": TokenType.AVG,
    "Min": TokenType.MIN,
    "Max": TokenType.MAX,
    "Median": TokenType.MEDIAN,
    "as": TokenType.AS,
    # Schema-calculus operators (Phase 3.2)
    "hide": TokenType.HIDE,
    "project": TokenType.PROJECT,
    # Z notation keywords
    "pk": TokenType.PK,
    "given": TokenType.GIVEN,
    "axdef": TokenType.AXDEF,
    "schema": TokenType.SCHEMA,
    "gendef": TokenType.GENDEF,
    "zed": TokenType.ZED,
    "syntax": TokenType.SYNTAX,
    "where": TokenType.WHERE,
    "end": TokenType.END,
    "Delta": TokenType.DELTA,
    "Xi": TokenType.XI,
    "theta": TokenType.THETA,
    "defs": TokenType.DEFS,
    # Conditional expression keywords
    "if": TokenType.IF,
    "then": TokenType.THEN,
    "else": TokenType.ELSE,
    "otherwise": TokenType.OTHERWISE,
    # Relation operators
    "comp": TokenType.COMP,
    "dom": TokenType.DOM,
    "ran": TokenType.RAN,
    "inv": TokenType.INV,
    "id": TokenType.ID,
    # Judgment operator
    "shows": TokenType.SHOWS,
    # Arithmetic
    "mod": TokenType.MOD,
    # Power set and finite set
    "P1": TokenType.POWER1,
    "P": TokenType.POWER,
    "F1": TokenType.FINSET1,
    "F": TokenType.FINSET,
    # Filter and bag operators
    "filter": TokenType.FILTER,
    "bag_union": TokenType.BAG_UNION,
    "bag_diff": TokenType.BAG_DIFF,
}

# Keywords that map to the same token type (aliases)
KEYWORD_ALIASES: dict[str, TokenType] = {
    "subset": TokenType.SUBSET,
    "subseteq": TokenType.SUBSET,
}

# All words the lexer treats as reserved — decoration is forbidden on these.
# Includes KEYWORD_TO_TOKEN entries, KEYWORD_ALIASES, and all colon-postfix
# pseudo-keywords matched by explicit string comparison in _scan_identifier.
# Using frozenset signals immutability and gives O(1) membership tests.
RESERVED_WORDS: frozenset[str] = frozenset(
    {
        # --- KEYWORD_TO_TOKEN entries ---
        "land",
        "lor",
        "lnot",
        "forall",
        "exists1",
        "exists",
        "mu",
        "lambda",
        "notin",
        "elem",
        "psubset",
        "union",
        "intersect",
        "setminus",
        "cross",
        "bigcup",
        "bigcap",
        # --- Relational algebra operators ---
        "sigma",
        "pi",
        "join",
        "div",
        "group",
        "ungroup",
        "extend",
        # --- Aggregator keywords (Phase 4.2) ---
        "Count",
        "Sum",
        "Avg",
        "Min",
        "Max",
        "Median",
        "as",
        # --- Schema-calculus operators ---
        "hide",
        "project",
        "pk",
        "given",
        "axdef",
        "schema",
        "gendef",
        "zed",
        "syntax",
        "where",
        "end",
        "Delta",
        "Xi",
        "theta",
        "defs",
        "if",
        "then",
        "else",
        "otherwise",
        "comp",
        "dom",
        "ran",
        "inv",
        "id",
        "shows",
        "mod",
        "P1",
        "P",
        "F1",
        "F",
        "filter",
        "bag_union",
        "bag_diff",
        # --- KEYWORD_ALIASES ---
        "subset",
        "subseteq",
        # --- Colon-postfix pseudo-keywords ---
        "ARGUE",
        "EQUIV",
        "EQUAL",
        "INFRULE",
        "PROOF",
        "TEXT",
        "PURETEXT",
        "LATEX",
        "TRUTH",
        "TABLE",
        "TITLE",
        "SUBTITLE",
        "AUTHOR",
        "DATE",
        "INSTITUTION",
        "CONTENTS",
        "PARTS",
        "BIBLIOGRAPHY",
        "BIBLIOGRAPHY_STYLE",
        "PAGEBREAK",
        "LINEBREAK",
        "NOFUZZ",
    }
)

# Single-character tokens that don't require lookahead.
# These can be dispatched directly without peek checks.
# Note: Characters like (, [, {, |, ., :, +, -, *, = require lookahead
# for multi-character operators, so they stay as if-statements.
SINGLE_CHAR_TOKENS: dict[str, TokenType] = {
    ")": TokenType.RPAREN,
    "]": TokenType.RBRACKET,
    "}": TokenType.RBRACE,
    ",": TokenType.COMMA,
    ";": TokenType.SEMICOLON,
    "#": TokenType.HASH,
    "~": TokenType.TILDE,
}

_SIGMA_PREDICATE_CLOSERS = {
    TokenType.LPAREN: TokenType.RPAREN,
    TokenType.LBRACKET: TokenType.RBRACKET,
    TokenType.LBRACE: TokenType.RBRACE,
    TokenType.LANGLE: TokenType.RANGLE,
    TokenType.LIMG: TokenType.RIMG,
    TokenType.LBIND: TokenType.RBIND,
}
_SIGMA_NON_ANGLE_CLOSERS = frozenset(_SIGMA_PREDICATE_CLOSERS.values()) - {
    TokenType.RANGLE
}
_SIGMA_COMPARISON_LEFT = frozenset(_SIGMA_PREDICATE_CLOSERS.values()) | {
    TokenType.IDENTIFIER,
    TokenType.NUMBER,
    TokenType.STRING,
    TokenType.TILDE,
    TokenType.PLUS,
    TokenType.STAR,
}


class LexerError(Exception):
    """Raised when lexer encounters invalid input."""

    # Instance variable type annotations
    message: str
    line: int
    column: int

    def __init__(self, message: str, line: int, column: int) -> None:
        """Initialize lexer error with position."""
        super().__init__(f"Line {line}, column {column}: {message}")
        self.message = message
        self.line = line
        self.column = column


class Lexer:
    """Tokenizes input text for txt2tex.

    Supports propositional logic, document structure, equivalence chains,
    predicate logic with quantifiers and mathematical notation, Z notation,
    relational operators (<->, |->, <|, |>, comp, ;, dom, ran, <<|, |>>, etc.),
    and function types (->, +->, >->, >+>, -->>, +->>, >->>).
    """

    # Instance variable type annotations
    text: str
    pos: int
    line: int
    column: int
    _in_solution_marker: bool
    _bind_depth: int  # Tracks nested {| ... |} binding bracket depth
    _token_buffer: list[Token]  # Buffer for tokens produced as lookahead side-effects

    def __init__(self, text: str) -> None:
        """Initialize lexer with input text."""
        self.text = text
        self.pos = 0
        self.line = 1
        self.column = 1
        self._in_solution_marker = False  # Track if inside ** ... **
        self._bind_depth = 0  # Track open {| ... |} nesting depth
        self._token_buffer = []  # Drain before scanning new characters

    def _raise_infinite_loop_error(
        self,
        context_msg: str,
        peek_pos: int | None = None,
        current_char: str | None = None,
    ) -> None:
        """
        Raise RuntimeError with diagnostic information about infinite loop.

        Args:
            context_msg: Description of where the loop occurred
            peek_pos: Optional peek position for detailed diagnostics
            current_char: Optional current character for diagnostics
        """
        context_start = max(0, self.pos - 20)
        context_end = min(len(self.text), self.pos + 20)
        context = repr(self.text[context_start:context_end])

        # Build detailed error message with all diagnostic info
        details = [
            (
                f"Infinite loop detected in lexer at position {self.pos}, "
                f"line {self.line}, column {self.column}: {context_msg}"
            ),
            f"Text length: {len(self.text)}",
            f"Context (-20/+20): {context}",
        ]

        if current_char is not None:
            details.append(f"Current char: {current_char!r}")
        if peek_pos is not None:
            details.append(f"Peek pos: {peek_pos}")
            details.append(f"Next 50 chars: {self.text[self.pos : self.pos + 50]!r}")

        raise RuntimeError("\n".join(details))

    def tokenize(self) -> list[Token]:
        """Tokenize entire input and return list of tokens."""
        tokens: list[Token] = []
        predicate_closers: list[tuple[TokenType, int]] = []
        while not self._at_end() or self._token_buffer:
            # Drain the side-effect buffer before consuming more characters.
            token = (
                self._token_buffer.pop(0) if self._token_buffer else self._scan_token()
            )
            if token is None:
                continue
            if predicate_closers:
                if (
                    predicate_closers[-1][0] == TokenType.RANGLE
                    and token.type in _SIGMA_NON_ANGLE_CLOSERS
                ):
                    self._resolve_sigma_less_than(token.type, tokens, predicate_closers)
                closer = _SIGMA_PREDICATE_CLOSERS.get(token.type)
                if closer is not None:
                    predicate_closers.append((closer, len(tokens)))
                elif token.type == predicate_closers[-1][0]:
                    predicate_closers.pop()
                elif token.type == TokenType.RBRACKET:
                    # End this bracket scope even if an inner delimiter is unclosed.
                    while predicate_closers.pop()[0] != TokenType.RBRACKET:
                        pass
                elif token.type == TokenType.RANGLE and token.value == ">":
                    # Here the ASCII glyph is a comparison. A sequence closer
                    # must match the innermost open delimiter.
                    token = Token(
                        TokenType.GREATER_THAN, token.value, token.line, token.column
                    )
            elif (
                token.type == TokenType.LBRACKET
                and tokens
                and tokens[-1].type == TokenType.SIGMA
            ):
                predicate_closers.append((TokenType.RBRACKET, len(tokens)))
            tokens.append(token)
        tokens.append(self._make_token(TokenType.EOF, ""))
        return tokens

    @staticmethod
    def _resolve_sigma_less_than(
        closer: TokenType,
        tokens: list[Token],
        predicate_closers: list[tuple[TokenType, int]],
    ) -> None:
        """Treat an unpaired ASCII '<' after an operand as a comparison."""
        scope_index = len(predicate_closers) - 1
        while predicate_closers[scope_index][0] == TokenType.RANGLE:
            _, opener_index = predicate_closers[scope_index]
            if (
                tokens[opener_index].value != "<"
                or tokens[opener_index - 1].type not in _SIGMA_COMPARISON_LEFT
            ):
                return
            scope_index -= 1
        if predicate_closers[scope_index][0] != closer:
            return
        # A paired '<...>' has already closed and keeps its sequence meaning.
        for _, opener_index in predicate_closers[scope_index + 1 :]:
            opener = tokens[opener_index]
            tokens[opener_index] = Token(
                TokenType.LESS_THAN, opener.value, opener.line, opener.column
            )
        del predicate_closers[scope_index + 1 :]

    def _at_end(self) -> bool:
        """Check if we've reached end of input."""
        return self.pos >= len(self.text)

    def _current_char(self) -> str:
        """Return current character or empty string if at end."""
        if self._at_end():
            return ""
        return self.text[self.pos]

    def _peek_char(self, offset: int = 1) -> str:
        """Look ahead at character without consuming it."""
        pos = self.pos + offset
        if pos >= len(self.text):
            return ""
        return self.text[pos]

    def _advance(self) -> str:
        """Consume and return current character, updating position."""
        if self._at_end():
            return ""
        char = self.text[self.pos]
        self.pos += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def _make_token(self, token_type: TokenType, value: str) -> Token:
        """Create token at current position."""
        return Token(token_type, value, self.line, self.column - len(value))

    def _scan_token(self) -> Token | None:  # noqa: C901
        """Scan next token from input."""
        start_line = self.line
        start_column = self.column

        char = self._current_char()

        # Whitespace (skip but track)
        if char in " \t":
            self._advance()
            return None  # Skip whitespace

        # Line comments: // ... (skip to end of line)
        if char == "/" and self._peek_char() == "/":
            # Skip the entire line including the newline
            while not self._at_end() and self._current_char() != "\n":
                self._advance()
            # Don't consume the newline - let normal newline handling do it
            return None

        # Newline (significant for multi-line documents)
        if char == "\n":
            self._advance()
            return Token(TokenType.NEWLINE, "\n", start_line, start_column)

        # Single-character token dispatch (no lookahead needed)
        # This replaces individual if-statements for ), ], }, ,, ;, #, ~
        if char in SINGLE_CHAR_TOKENS:
            self._advance()
            return Token(SINGLE_CHAR_TOKENS[char], char, start_line, start_column)

        # Section marker: ===
        # When followed by a closing === on the same line, capture the raw title
        # text between them as a TEXT token so the parser receives verbatim content
        # without inter-character whitespace padding from the math-token pipeline.
        if char == "=" and self._peek_char() == "=" and self._peek_char(2) == "=":
            # Scan ahead to detect the pattern: === <text> === on one line.
            # We look for a closing "===" before the next newline.
            scan = self.pos + 3  # skip past the opening ===
            found_close = -1
            while scan < len(self.text) and self.text[scan] != "\n":
                if (
                    self.text[scan] == "="
                    and scan + 1 < len(self.text)
                    and self.text[scan + 1] == "="
                    and scan + 2 < len(self.text)
                    and self.text[scan + 2] == "="
                ):
                    found_close = scan
                    break
                scan += 1

            if found_close != -1:
                # Consume the opening ===
                self._advance()
                self._advance()
                self._advance()
                open_marker = Token(
                    TokenType.SECTION_MARKER, "===", start_line, start_column
                )

                # Capture raw title text between the two === markers,
                # stripping leading/trailing whitespace.
                raw_title_start = self.pos
                while self.pos < found_close:
                    self._advance()
                raw_title = self.text[raw_title_start : self.pos].strip()

                # Consume the closing ===
                close_line = self.line
                close_column = self.column
                self._advance()
                self._advance()
                self._advance()
                close_marker = Token(
                    TokenType.SECTION_MARKER, "===", close_line, close_column
                )

                # The lexer returns one token at a time, so we store the extras
                # in a small buffer.  _scan_token() is the only call site; we
                # shadow it by inserting a helper that drains the buffer first.
                # Emit open marker now; buffer the title TEXT token and the
                # closing SECTION_MARKER so subsequent _scan_token() calls
                # return them in order.
                title_token = Token(TokenType.TEXT, raw_title, start_line, start_column)
                self._token_buffer.append(title_token)
                self._token_buffer.append(close_marker)
                return open_marker

            # No closing === on this line — emit a bare === marker as before.
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.SECTION_MARKER, "===", start_line, start_column)

        # Multi-character operators
        if char == "=" and self._peek_char() == ">":
            self._advance()
            self._advance()
            return Token(TokenType.IMPLIES, "=>", start_line, start_column)

        if char == "<" and self._peek_char() == "=" and self._peek_char(2) == ">":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.IFF, "<=>", start_line, start_column)

        # Relation type operator: <->
        if char == "<" and self._peek_char() == "-" and self._peek_char(2) == ">":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.RELATION, "<->", start_line, start_column)

        # Solution marker: **
        if char == "*" and self._peek_char() == "*":
            self._advance()
            self._advance()
            # Toggle solution marker context (opening or closing **)
            self._in_solution_marker = not self._in_solution_marker
            return Token(TokenType.SOLUTION_MARKER, "**", start_line, start_column)

        # Part label: (a), (b), ..., (j), (aa), (ab), etc.
        # Only match at start of line to avoid function app conflict
        # Single letters restricted to (a)-(j) to avoid conflict with vars like (x), (s)
        # Multi-letter (2+) allowed for extended numbering: (aa), (ab), (ba), (bb), ...
        # Must be followed by whitespace/newline (structural) not operators (expression)
        if char == "(" and start_column == 1:
            # Peek ahead to check for part label pattern
            lookahead_pos = 1
            label_chars = ""

            # Collect consecutive lowercase letters
            while True:
                peek_char = self._peek_char(lookahead_pos)
                if peek_char.islower():
                    label_chars += peek_char
                    lookahead_pos += 1
                else:
                    break

            # Check if we have valid part label:
            # - Single letter (a)-(j), OR
            # - Multi-letter (2+): (aa), (ab), (abc), etc.
            # Must be followed by ')' and then whitespace/newline
            if label_chars and self._peek_char(lookahead_pos) == ")":
                is_valid_label = False
                if len(label_chars) == 1 and "a" <= label_chars[0] <= "j":
                    is_valid_label = True  # (a)-(j)
                elif len(label_chars) >= 2:
                    is_valid_label = True  # (aa), (ab), etc.

                if is_valid_label:
                    char_after = self._peek_char(lookahead_pos + 1)
                    # Part labels are structural - must be followed by space/tab/newline
                    # NOT EOF - that would match (x) in parse_expr("(x)")
                    if char_after in (" ", "\t", "\n"):
                        self._advance()  # consume '('
                        # Consume all label characters
                        for _ in label_chars:
                            self._advance()
                        self._advance()  # consume ')'
                        return Token(
                            TokenType.PART_LABEL,
                            f"({label_chars})",
                            start_line,
                            start_column,
                        )

        # Relational image operators: (| and |)
        # Check before simple parentheses
        if char == "(" and self._peek_char() == "|":
            self._advance()
            self._advance()
            return Token(TokenType.LIMG, "(|", start_line, start_column)

        # Parentheses
        if char == "(":
            self._advance()
            return Token(TokenType.LPAREN, "(", start_line, start_column)

        # Brackets (for justifications and generics)
        # Note: Bag literals [[...]] are handled at parser level, not lexer level
        # to avoid conflicts with nested brackets like Type[List[N]]
        if char == "[":
            self._advance()
            return Token(TokenType.LBRACKET, "[", start_line, start_column)

        # Binding bracket left {| — check before bare {
        if char == "{" and self._peek_char() == "|":
            self._advance()
            self._advance()
            self._bind_depth += 1
            return Token(TokenType.LBIND, "{|", start_line, start_column)

        # Braces (for sets and grouping subscripts/superscripts)
        if char == "{":
            self._advance()
            return Token(TokenType.LBRACE, "{", start_line, start_column)

        # Maplet operator: |-> - check before | alone
        if char == "|" and self._peek_char() == "-" and self._peek_char(2) == ">":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.MAPLET, "|->", start_line, start_column)

        # Range subtraction operator: |>> - check before |> and | alone
        if char == "|" and self._peek_char() == ">" and self._peek_char(2) == ">":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.NRRES, "|>>", start_line, start_column)

        # Range restriction operator: |> - check before | alone
        if char == "|" and self._peek_char() == ">":
            self._advance()
            self._advance()
            return Token(TokenType.RRES, "|>", start_line, start_column)

        # Relational image right bracket: |) - check before | alone
        if char == "|" and self._peek_char() == ")":
            self._advance()
            self._advance()
            return Token(TokenType.RIMG, "|)", start_line, start_column)

        # Binding bracket right |} — only emit RBIND when inside an open {|.
        # If _bind_depth is 0, fall through and lex as bare | then bare }.
        # This prevents { x : N | x > 0|} from silently swallowing the
        # closing pipe+brace as an RBIND when no binding is open.
        if char == "|" and self._peek_char() == "}" and self._bind_depth > 0:
            self._advance()
            self._advance()
            self._bind_depth -= 1
            return Token(TokenType.RBIND, "|}", start_line, start_column)

        # Pipe (for truth tables and quantifiers)
        if char == "|":
            self._advance()
            return Token(TokenType.PIPE, "|", start_line, start_column)

        # Ellipsis ... - check before range operator
        if char == "." and self._peek_char() == "." and self._peek_char(2) == ".":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.ELLIPSIS, "...", start_line, start_column)

        # Range operator .. - check before period alone
        if char == "." and self._peek_char() == ".":
            self._advance()
            self._advance()
            return Token(TokenType.RANGE, "..", start_line, start_column)

        # Period (for sentences in paragraphs and tuple projection)
        if char == ".":
            self._advance()
            return Token(TokenType.PERIOD, ".", start_line, start_column)

        # Free type operator ::= - check before :: and :
        if char == ":" and self._peek_char() == ":" and self._peek_char(2) == "=":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.FREE_TYPE, "::=", start_line, start_column)

        # Double colon :: (sibling marker in proofs) - check before : alone
        if char == ":" and self._peek_char() == ":":
            self._advance()
            self._advance()
            return Token(TokenType.DOUBLE_COLON, "::", start_line, start_column)

        # Colon (for quantifiers and declarations)
        if char == ":":
            self._advance()
            return Token(TokenType.COLON, ":", start_line, start_column)

        # Comparison operators
        # Check <= and >= before < and >
        # But watch out for <=> and <-> which are handled earlier
        # Domain subtraction operator: <<| - check before <| and < alone
        if char == "<" and self._peek_char() == "<" and self._peek_char(2) == "|":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.NDRES, "<<|", start_line, start_column)

        # Domain restriction operator: <| - check before < alone
        if char == "<" and self._peek_char() == "|":
            self._advance()
            self._advance()
            return Token(TokenType.DRES, "<|", start_line, start_column)

        if char == "<" and self._peek_char() == "=" and self._peek_char(2) != ">":
            self._advance()
            self._advance()
            return Token(TokenType.LESS_EQUAL, "<=", start_line, start_column)

        # ASCII sequence brackets <> as alternative to Unicode ⟨⟩
        # Recognize < as LANGLE when followed by: >, identifier, digit, (, or <
        # This handles: <>, <x>, <1>, <(expr)>, <<nested>>
        if char == "<":
            next_char = self._peek_char()
            # < followed by > is always empty sequence: <>
            # < followed by letter/digit is sequence literal: <x>, <1>
            # < followed by ( could be sequence with tuple: <(a, b)>
            # < followed by < is nested sequence: <<a>>
            # Otherwise it's comparison: x < y
            if next_char in (">", "(", "<") or next_char.isalnum():
                self._advance()
                return Token(TokenType.LANGLE, "<", start_line, start_column)
            # It's a comparison operator
            self._advance()
            return Token(TokenType.LESS_THAN, "<", start_line, start_column)

        if char == ">" and self._peek_char() == "=":
            self._advance()
            self._advance()
            return Token(TokenType.GREATER_EQUAL, ">=", start_line, start_column)

        # Schema piping operator >> (Phase 3.2) — two consecutive > characters
        # preceded by whitespace (i.e., used as an operator, not as two closing
        # RANGLE brackets from nested sequences like <<a>, <b>>).
        # We require whitespace before the first > to distinguish S >> T from
        # the closing >> in <<a>, <b>>.
        if char == ">" and self._peek_char() == ">":
            prev_pos = self.pos - 1
            has_space_before = prev_pos >= 0 and self.text[prev_pos] in " \t"
            if has_space_before:
                self._advance()
                self._advance()
                return Token(TokenType.PIPE_PIPE, ">>", start_line, start_column)

        # Function type operators starting with >
        # Check 4-character first: >->>
        if (
            char == ">"
            and self._peek_char() == "-"
            and self._peek_char(2) == ">"
            and self._peek_char(3) == ">"
        ):
            self._advance()
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.BIJECTION, ">->>", start_line, start_column)

        # Check 3-character: >+>, >->
        if char == ">" and self._peek_char() == "+" and self._peek_char(2) == ">":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.PINJ, ">+>", start_line, start_column)

        if char == ">" and self._peek_char() == "-" and self._peek_char(2) == ">":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.TINJ, ">->", start_line, start_column)

        # ASCII sequence brackets - recognize > as RANGLE
        # Key distinction: <x> has NO space before >, but x > 0 HAS space
        # > is RANGLE if: no space before AND previous char is alphanumeric/</)/ ,
        # > is GREATER_THAN if: space before OR previous char is operator/etc
        if char == ">":
            # Check if there's whitespace immediately before >
            prev_pos = self.pos - 1
            if prev_pos >= 0 and self.text[prev_pos] in " \t":
                # There's whitespace before >, so it's a comparison: x > y
                self._advance()
                return Token(TokenType.GREATER_THAN, ">", start_line, start_column)

            # No whitespace, check what character comes before
            if prev_pos >= 0:
                prev_char = self.text[prev_pos]
                # If previous char suggests we're closing a sequence, this is RANGLE
                # < for <>, alphanumeric for <x>, ) for <(a)>, , for <a, b>
                if prev_char.isalnum() or prev_char in ("<", ">", ")", ","):
                    self._advance()
                    return Token(TokenType.RANGLE, ">", start_line, start_column)

            # Otherwise it's a comparison operator
            self._advance()
            return Token(TokenType.GREATER_THAN, ">", start_line, start_column)

        # Not equal != - check before other operators
        if char == "!" and self._peek_char() == "=":
            self._advance()
            self._advance()
            return Token(TokenType.NOT_EQUAL, "!=", start_line, start_column)

        # Not equal /= (Z notation slash negation)
        if char == "/" and self._peek_char() == "=":
            self._advance()
            self._advance()
            return Token(TokenType.NOT_EQUAL, "/=", start_line, start_column)

        # Not in /in (Z notation slash negation)
        # Check for /in followed by non-alphanumeric (not part of identifier)
        if (
            char == "/"
            and self._peek_char() == "i"
            and self._peek_char(2) == "n"
            and not self._peek_char(3).isalnum()
            and self._peek_char(3) != "_"
        ):
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.NOTIN, "/in", start_line, start_column)

        # Bare slash — separator in schema rename pairs S[a/b] (Phase 3.1)
        if char == "/":
            self._advance()
            return Token(TokenType.SLASH, "/", start_line, start_column)

        # Abbreviation operator == - check before = alone
        # Already checked for === and => earlier
        if char == "=" and self._peek_char() == "=":
            self._advance()
            self._advance()
            return Token(TokenType.ABBREV, "==", start_line, start_column)

        # Equals - but not =>, ==, or === which are handled earlier
        if char == "=":
            self._advance()
            return Token(TokenType.EQUALS, "=", start_line, start_column)

        # Math operators
        # Caret: ^ can mean superscript OR sequence concatenation
        # Whitespace-sensitive disambiguation:
        # - Space/tab/newline before ^ → concatenation (CAT)
        # - No space before ^ → exponentiation (CARET)
        # - Special case: >^< → error (missing required space)
        if char == "^":
            # Check if there's whitespace immediately before ^
            has_space_before = self.pos > 0 and self.text[self.pos - 1] in " \t\n"

            # Special case: >^< pattern (sequence concat without space)
            # This is a common mistake - provide helpful error message
            if (
                self.pos > 0
                and self.text[self.pos - 1] == ">"
                and self.pos + 1 < len(self.text)
                and self.text[self.pos + 1] == "<"
            ):
                raise LexerError(
                    "Sequence concatenation requires space: use '> ^ <' not '>^<'",
                    line=start_line,
                    column=start_column,
                )

            # Space before ^ → concatenation
            if has_space_before:
                self._advance()
                return Token(TokenType.CAT, "^", start_line, start_column)

            # No space → exponentiation
            self._advance()
            return Token(TokenType.CARET, "^", start_line, start_column)

        # Function type operators starting with +
        # Check 4-character first: +->>
        if (
            char == "+"
            and self._peek_char() == "-"
            and self._peek_char(2) == ">"
            and self._peek_char(3) == ">"
        ):
            self._advance()
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.PSURJ, "+->>", start_line, start_column)

        # Check 3-character: +->
        if char == "+" and self._peek_char() == "-" and self._peek_char(2) == ">":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.PFUN, "+->", start_line, start_column)

        # Override operator: ++
        if char == "+" and self._peek_char() == "+":
            self._advance()
            self._advance()
            return Token(TokenType.OVERRIDE, "++", start_line, start_column)

        if char == "+":
            self._advance()
            return Token(TokenType.PLUS, "+", start_line, start_column)

        # Note: * is used for both SOLUTION_MARKER (**) and STAR (*)
        # ** is checked earlier, so single * is safe here
        if char == "*":
            self._advance()
            return Token(TokenType.STAR, "*", start_line, start_column)

        # Function type operators starting with -
        # Check 4-character first: -->>
        if (
            char == "-"
            and self._peek_char() == "-"
            and self._peek_char(2) == ">"
            and self._peek_char(3) == ">"
        ):
            self._advance()
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.TSURJ, "-->>", start_line, start_column)

        # Check 3-character: -|> (partial injection alternative)
        if char == "-" and self._peek_char() == "|" and self._peek_char(2) == ">":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.PINJ_ALT, "-|>", start_line, start_column)

        # Check 2-character: ->
        if char == "-" and self._peek_char() == ">":
            self._advance()
            self._advance()
            return Token(TokenType.TFUN, "->", start_line, start_column)

        # Visual separator lines (-----, ===== etc.)
        # If at start of line and followed by many more of the same character,
        # treat as TEXT
        if start_column == 1 and char == "-":
            # Check if this is a separator line (many dashes)
            consecutive_dashes = 1
            temp_pos = self.pos + 1
            while temp_pos < len(self.text) and self.text[temp_pos] == "-":
                consecutive_dashes += 1
                temp_pos += 1
            # If 10+ consecutive dashes at start of line, treat as TEXT separator
            if consecutive_dashes >= 10:
                text_start = self.pos
                while not self._at_end() and self._current_char() != "\n":
                    self._advance()
                text_content = self.text[text_start : self.pos]
                return Token(TokenType.TEXT, text_content, start_line, start_column)

        # Check for --- (derive separator in INFRULE)
        if char == "-" and self._peek_char() == "-" and self._peek_char(2) == "-":
            self._advance()
            self._advance()
            self._advance()
            return Token(TokenType.DERIVE, "---", start_line, start_column)

        # Standalone minus (subtraction/negation)
        if char == "-":
            self._advance()
            return Token(TokenType.MINUS, "-", start_line, start_column)

        # Identifiers and keywords (allow underscore in identifiers)
        if char.isalpha() or char == "_":
            return self._scan_identifier(start_line, start_column)

        # Numbers and digit-starting identifiers
        # Digit-starting identifiers: 2_items (digit followed by underscore+letter)
        # Pure numbers: 479 (digits only)
        # Finite function operator: 77->
        if (
            char == "7"
            and self._peek_char() == "7"
            and self._peek_char(2) == "-"
            and self._peek_char(3) == ">"
        ):
            self._advance()  # 7
            self._advance()  # 7
            self._advance()  # -
            self._advance()  # >
            return Token(TokenType.FINFUN, "77->", start_line, start_column)

        if char.isdigit():
            # Peek ahead to determine if this is identifier or number
            # Scan all digits first
            temp_pos = self.pos
            while temp_pos < len(self.text) and self.text[temp_pos].isdigit():
                temp_pos += 1

            # Check if followed by underscore and then letter/digit
            # Pattern: 2_items (digit+underscore+alphanumeric)
            if (
                temp_pos < len(self.text)
                and self.text[temp_pos] == "_"
                and temp_pos + 1 < len(self.text)
                and (self.text[temp_pos + 1].isalnum())
            ):
                # It's an identifier starting with digits
                return self._scan_identifier(start_line, start_column)

            # It's a plain number
            return self._scan_number(start_line, start_column)

        # Unicode symbols
        if char == "×":  # noqa: RUF001
            self._advance()
            return Token(TokenType.CROSS, "×", start_line, start_column)  # noqa: RUF001

        # Set difference operator OR line continuation
        if char == "\\":
            # Look ahead for newline (continuation marker)
            peek_pos = 1
            # Skip optional whitespace after backslash
            # Safety limit to prevent infinite loops
            max_iterations = 10000
            iterations = 0
            # Bug fix: empty string is "in" any string in Python,
            # so we must check for it explicitly
            ch = self._peek_char(peek_pos)
            while ch != "" and ch in " \t":
                peek_pos += 1
                ch = self._peek_char(peek_pos)
                iterations += 1
                if iterations >= max_iterations:
                    self._raise_infinite_loop_error(
                        "skipping whitespace after backslash",
                        peek_pos=peek_pos,
                        current_char=char,
                    )

            # If followed by newline, it's a continuation marker
            if self._peek_char(peek_pos) == "\n":
                self._advance()  # consume \
                # Consume optional trailing whitespace
                # Safety limit to prevent infinite loops
                iterations = 0
                while self._current_char() in " \t":
                    self._advance()
                    iterations += 1
                    if iterations >= max_iterations:
                        self._raise_infinite_loop_error(
                            "consuming trailing whitespace after backslash-newline"
                        )
                # Don't consume newline - let it be a separate token
                return Token(TokenType.CONTINUATION, "\\", start_line, start_column)

            # Not followed by newline → set difference operator
            self._advance()
            return Token(TokenType.SETMINUS, "\\", start_line, start_column)

        # Sequence literals - Unicode angle brackets
        if char == "⟨":
            self._advance()
            return Token(TokenType.LANGLE, "⟨", start_line, start_column)

        if char == "⟩":
            self._advance()
            return Token(TokenType.RANGLE, "⟩", start_line, start_column)

        # Sequence concatenation
        if char == "⌢":
            self._advance()
            return Token(TokenType.CAT, "⌢", start_line, start_column)

        # Sequence filter
        if char == "↾":
            self._advance()
            return Token(TokenType.FILTER, "↾", start_line, start_column)

        # Bag union
        if char == "⊎":
            self._advance()
            return Token(TokenType.BAG_UNION, "⊎", start_line, start_column)

        # Apostrophe handling: two distinct cases.
        #
        # 1. Contraction / possessive suffix: ' immediately follows an alnum char
        #    (e.g., Morgan's — the preceding identifier was already returned, now
        #    we see "'s").  Consume the apostrophe + trailing alpha run and emit
        #    as IDENTIFIER so the section-title reconstructor sees "'s" as a token.
        #
        # 2. String literal: ' at a word boundary (preceded by non-alnum or at
        #    start of input).  Scan as quoted string literal.
        if char == "'":
            prev_alnum = self.pos > 0 and self.text[self.pos - 1].isalnum()
            if prev_alnum and self._peek_char().isalpha():
                # Contraction suffix like "'s", "'t", "'re"
                start_pos = self.pos
                self._advance()  # consume '
                while not self._at_end() and self._current_char().isalpha():
                    self._advance()
                return Token(
                    TokenType.IDENTIFIER,
                    self.text[start_pos : self.pos],
                    start_line,
                    start_column,
                )
            if not prev_alnum:
                return self._scan_string_literal(start_line, start_column)

        # Unknown character
        raise LexerError(f"Unexpected character: {char!r}", self.line, self.column)

    def _scan_identifier(self, start_line: int, start_column: int) -> Token:  # noqa: C901
        """Scan identifier or keyword."""
        start_pos = self.pos

        # Check for special o9 operator - composition
        if self._current_char() == "o" and self._peek_char() == "9":
            self._advance()  # consume 'o'
            self._advance()  # consume '9'
            return Token(TokenType.CIRC, "o9", start_line, start_column)

        # Consume the alnum/underscore run.
        while not self._at_end():
            current = self._current_char()
            if current.isalnum() or current == "_":
                self._advance()
            else:
                break

        # Consume any trailing decoration suffix per Z RM §3.3:
        # primes ('), inputs (?), outputs (!).
        #
        # Rules:
        #   - Decorations apply to names, not reserved keywords (Z RM §3.3).
        #     If the alnum run is a keyword, raise LexerError before consuming.
        #   - Primes are unlimited: s'', s''' are all valid.
        #   - ? and ! appear at most once each (jms round-1 confirmation).
        #     A second ? or ! raises LexerError.
        #   - ' is consumed only when NOT followed by alpha, preserving English
        #     possessives and contractions (Morgan's, don't).
        # Note: '!=' is tokenised earlier as NOT_EQUAL; a bare '!' after an
        # alnum run does not collide with that path.
        base_end = self.pos  # position after the alnum run (before decoration)
        base_value = self.text[start_pos:base_end]

        # Reject decoration on reserved keywords (Z RM §3.3: names, not keywords).
        # RESERVED_WORDS covers KEYWORD_TO_TOKEN, KEYWORD_ALIASES, and all
        # colon-postfix pseudo-keywords (ARGUE, PROOF, TEXT, TRUTH, …).
        if base_value in RESERVED_WORDS and not self._at_end():
            next_ch = self._current_char()
            if next_ch in ("'", "?", "!"):
                # Point the error at the decoration character, not the keyword start.
                deco_line = self.line
                deco_column = self.column
                msg = f"Cannot decorate reserved keyword {base_value!r}"
                raise LexerError(msg, deco_line, deco_column)

        seen_question = False
        seen_bang = False
        while not self._at_end():
            current = self._current_char()
            if current == "?":
                if seen_question:
                    # Point at the duplicate decoration character.
                    msg = f"Multiple '?' decorators in identifier {base_value!r}"
                    raise LexerError(msg, self.line, self.column)
                seen_question = True
                self._advance()
            elif current == "!":
                if seen_bang:
                    msg = f"Multiple '!' decorators in identifier {base_value!r}"
                    raise LexerError(msg, self.line, self.column)
                seen_bang = True
                self._advance()
            elif current == "'" and not self._peek_char().isalpha():
                self._advance()
            else:
                break

        value = self.text[start_pos : self.pos]

        # Check for multi-word keyword: TRUTH TABLE:
        if value == "TRUTH" and self._current_char() == " ":
            saved_pos = self.pos
            saved_line = self.line
            saved_column = self.column

            self._advance()  # skip space
            # Skip additional spaces
            while self._current_char() == " ":
                self._advance()

            # Check for "TABLE:"
            if (
                self._current_char() == "T"
                and self._peek_char() == "A"
                and self._peek_char(2) == "B"
                and self._peek_char(3) == "L"
                and self._peek_char(4) == "E"
                and self._peek_char(5) == ":"
            ):
                # Consume "TABLE:"
                for _ in range(6):
                    self._advance()
                return Token(
                    TokenType.TRUTH_TABLE, "TRUTH TABLE:", start_line, start_column
                )
            # Not "TABLE:", restore position
            self.pos = saved_pos
            self.line = saved_line
            self.column = saved_column

        # Check for ARGUE: or EQUIV: keywords (both map to ARGUE token)
        # EQUIV is backwards-compatible alias for ARGUE
        if (value == "ARGUE" or value == "EQUIV") and self._current_char() == ":":
            self._advance()  # Consume ':'
            keyword = f"{value}:"
            return Token(TokenType.ARGUE, keyword, start_line, start_column)

        # Check for EQUAL: keyword (expression equality chain, uses = connective)
        if value == "EQUAL" and self._current_char() == ":":
            self._advance()  # Consume ':'
            return Token(TokenType.EQUAL, "EQUAL:", start_line, start_column)

        # Check for INFRULE: keyword
        if value == "INFRULE" and self._current_char() == ":":
            self._advance()  # Consume ':'
            return Token(TokenType.INFRULE, "INFRULE:", start_line, start_column)

        # Check for PROOF: keyword
        if value == "PROOF" and self._current_char() == ":":
            self._advance()  # Consume ':'
            return Token(TokenType.PROOF, "PROOF:", start_line, start_column)

        # Check for TEXT: keyword - capture rest of line as raw text
        if value == "TEXT" and self._current_char() == ":":
            self._advance()  # Consume ':'

            # Skip any whitespace after the colon
            while not self._at_end() and self._current_char() in " \t":
                self._advance()

            # Capture the rest of the line as raw text (don't tokenize)
            text_start = self.pos
            while not self._at_end() and self._current_char() != "\n":
                self._advance()

            # Extract the raw text content
            text_content = self.text[text_start : self.pos]

            return Token(TokenType.TEXT, text_content, start_line, start_column)

        # Check for PURETEXT: keyword - capture rest of line as completely raw text
        if value == "PURETEXT" and self._current_char() == ":":
            self._advance()  # Consume ':'

            # Skip any whitespace after the colon
            while not self._at_end() and self._current_char() in " \t":
                self._advance()

            # Capture the rest of the line as raw text (don't tokenize)
            text_start = self.pos
            while not self._at_end() and self._current_char() != "\n":
                self._advance()

            # Extract the raw text content
            text_content = self.text[text_start : self.pos]

            return Token(TokenType.PURETEXT, text_content, start_line, start_column)

        # Check for LATEX: keyword — two forms:
        #   Single-line:  LATEX: <content>   (non-empty on same line)
        #   Multi-line:   LATEX:             (only whitespace before newline)
        # The distinguishing rule: peek past the colon; if ONLY optional
        # whitespace remains before the newline (or EOF), open a multi-line
        # block.  Any non-whitespace character means single-line.
        if value == "LATEX" and self._current_char() == ":":
            self._advance()  # Consume ':'

            # Scan ahead to decide form — do NOT advance pos yet.
            scan = self.pos
            while scan < len(self.text) and self.text[scan] in " \t":
                scan += 1
            # Multi-line only when a newline follows the optional whitespace.
            # At EOF without a newline the single-line form is used.
            rest_is_blank = scan < len(self.text) and self.text[scan] == "\n"

            if rest_is_blank:
                # Multi-line block: slurp body until column-0 END.
                # Consume any trailing whitespace on the LATEX: line.
                while not self._at_end() and self._current_char() in " \t":
                    self._advance()
                # Consume the newline ending the LATEX: line.
                if not self._at_end() and self._current_char() == "\n":
                    self._advance()
                # Slurp body lines verbatim until column-0 END.
                latex_block_lines: list[str] = []
                found_end = False
                while not self._at_end():
                    line_start = self.pos
                    while not self._at_end() and self._current_char() != "\n":
                        self._advance()
                    raw_line = self.text[line_start : self.pos]
                    if not self._at_end() and self._current_char() == "\n":
                        self._advance()
                    if raw_line == "END":
                        found_end = True
                        break
                    latex_block_lines.append(raw_line)
                if not found_end:
                    raise LexerError(
                        f"LATEX: block opened at line {start_line} has no closing END",
                        start_line,
                        start_column,
                    )
                body = "\n".join(latex_block_lines)
                return Token(TokenType.RAW_LATEX_BLOCK, body, start_line, start_column)
            # Single-line: skip whitespace, capture rest of line.
            while not self._at_end() and self._current_char() in " \t":
                self._advance()
            text_start = self.pos
            while not self._at_end() and self._current_char() != "\n":
                self._advance()
            text_content = self.text[text_start : self.pos]
            return Token(TokenType.LATEX, text_content, start_line, start_column)

        # Check for title metadata keywords: TITLE:, AUTHOR:, DATE:, etc.
        title_keywords = {
            "TITLE": TokenType.TITLE,
            "SUBTITLE": TokenType.SUBTITLE,
            "AUTHOR": TokenType.AUTHOR,
            "DATE": TokenType.DATE,
            "INSTITUTION": TokenType.INSTITUTION,
        }
        if value in title_keywords and self._current_char() == ":":
            token_type = title_keywords[value]
            self._advance()  # Consume ':'

            # Skip any whitespace after the colon
            while not self._at_end() and self._current_char() in " \t":
                self._advance()

            # Capture the rest of the line as raw text (don't tokenize)
            text_start = self.pos
            while not self._at_end() and self._current_char() != "\n":
                self._advance()

            # Extract the raw text content
            text_content = self.text[text_start : self.pos]

            return Token(token_type, text_content, start_line, start_column)

        # Check for CONTENTS: keyword (table of contents)
        if value == "CONTENTS" and self._current_char() == ":":
            self._advance()  # Consume ':'
            # Skip whitespace after colon
            while not self._at_end() and self._current_char() in " \t":
                self._advance()
            # Capture optional depth parameter (e.g., "full" or "2")
            depth_start = self.pos
            while not self._at_end() and self._current_char() not in "\n":
                self._advance()
            depth_value = self.text[depth_start : self.pos].strip()
            return Token(TokenType.CONTENTS, depth_value, start_line, start_column)

        # Check for PARTS: keyword (parts formatting style)
        if value == "PARTS" and self._current_char() == ":":
            self._advance()  # Consume ':'
            # Skip whitespace after colon
            while not self._at_end() and self._current_char() in " \t":
                self._advance()
            # Capture style value (e.g., "inline" or "subsection")
            style_start = self.pos
            while not self._at_end() and self._current_char() not in "\n":
                self._advance()
            style_value = self.text[style_start : self.pos].strip()
            return Token(TokenType.PARTS, style_value, start_line, start_column)

        # Check for BIBLIOGRAPHY: keyword (bibliography file)
        if value == "BIBLIOGRAPHY" and self._current_char() == ":":
            self._advance()  # Consume ':'
            # Skip whitespace after colon
            while not self._at_end() and self._current_char() in " \t":
                self._advance()
            # Capture filename (e.g., "references.bib")
            file_start = self.pos
            while not self._at_end() and self._current_char() not in "\n":
                self._advance()
            file_value = self.text[file_start : self.pos].strip()
            return Token(TokenType.BIBLIOGRAPHY, file_value, start_line, start_column)

        # Check for BIBLIOGRAPHY_STYLE: keyword (bibliography style)
        if value == "BIBLIOGRAPHY_STYLE" and self._current_char() == ":":
            self._advance()  # Consume ':'
            # Skip whitespace after colon
            while not self._at_end() and self._current_char() in " \t":
                self._advance()
            # Capture style name (e.g., "harvard", "plainnat")
            style_start = self.pos
            while not self._at_end() and self._current_char() not in "\n":
                self._advance()
            style_value = self.text[style_start : self.pos].strip()
            return Token(
                TokenType.BIBLIOGRAPHY_STYLE, style_value, start_line, start_column
            )

        # Check for LINEBREAK: keyword
        if value == "LINEBREAK" and self._current_char() == ":":
            self._advance()  # Consume ':'
            return Token(TokenType.LINEBREAK, "LINEBREAK:", start_line, start_column)

        # Check for PAGEBREAK: keyword
        if value == "PAGEBREAK" and self._current_char() == ":":
            self._advance()  # Consume ':'
            return Token(TokenType.PAGEBREAK, "PAGEBREAK:", start_line, start_column)

        # Check for B: keyword — B-machine verbatim block.
        # Consume body lines verbatim until a line that is exactly "END" at
        # column 0 (no leading whitespace, optional trailing newline). The
        # END line itself is included in the body: in B-Method, END is the
        # machine's own keyword, not a delimiter txt2tex invented.
        if value == "B" and self._current_char() == ":":
            self._advance()  # consume ':'
            body = self._scan_verbatim_block(
                "B", start_line, start_column, keep_terminator=True
            )
            return Token(TokenType.B_BLOCK, body, start_line, start_column)

        # Check for CODE: keyword — general verbatim code fence (SQL,
        # PL/pgSQL, etc). Shares B:'s lexing, AST node (BMachine), and
        # rendering; the terminating END is a pure delimiter here, so it is
        # consumed rather than rendered (unlike B:'s own END keyword).
        if value == "CODE" and self._current_char() == ":":
            self._advance()  # consume ':'
            body = self._scan_verbatim_block(
                "CODE", start_line, start_column, keep_terminator=False
            )
            return Token(TokenType.B_BLOCK, body, start_line, start_column)

        # Check for NOFUZZ: keyword — a one-line modifier marking the
        # immediately-following box paragraph (axdef/schema/gendef/given
        # type/free type/abbreviation) as genuine Z the fuzz type checker
        # cannot parse (e.g. `n = n^2`, where fuzz reads `^` as relation
        # iteration).  The reason (rest of the line) is *mandatory* — an
        # undocumented waiver is a lex error, not a silent no-op.  Unlike
        # B:/LATEX:, there is no slurped body: the parser parses the next
        # box paragraph through its normal grammar (see
        # _parse_nofuzz_modifier) and stamps the reason onto that node.
        if value == "NOFUZZ" and self._current_char() == ":":
            self._advance()  # Consume ':'

            # Skip whitespace after the colon.
            while not self._at_end() and self._current_char() in " \t":
                self._advance()

            # Capture the reason: the rest of the header line.
            reason_start = self.pos
            while not self._at_end() and self._current_char() != "\n":
                self._advance()
            reason = self.text[reason_start : self.pos].strip()
            if not reason:
                raise LexerError(
                    f"NOFUZZ: at line {start_line} has no reason — state why "
                    f"fuzz cannot check this content, e.g. "
                    f"'NOFUZZ: fuzz reads ^ as relational iteration'",
                    start_line,
                    start_column,
                )

            return Token(TokenType.NOFUZZ, reason, start_line, start_column)

        # Auto-detect prose paragraphs BEFORE keyword checks
        # Also detect prose after part labels (any column)
        # Check for capitalized prose starters
        # Exclude articles (A, An) that might be type names
        prose_starters = {
            "The",
            "This",
            "These",
            "Those",
            "That",
            "We",
            "It",
            "They",
            "There",
            "Here",
            "In",
            "On",
            "At",
            "For",
            "When",
            "Where",
            "Why",
            "How",
            "What",
            "If",
            "Since",
            "Because",
            "Although",
            "While",
            "Each",
            "Every",
            "Some",
            "All",
            "Any",
            "By",
            "From",
            "To",
            "With",
            "Without",
            "First",
            "Second",
            "Third",
            "Finally",
            "Next",
            "Then",
            "Note",
            "Consider",
            "Suppose",
            "Recall",
            "Let",
            "Given",
            "Assuming",
            "Hence",
            "Thus",
            "Therefore",
            "Show",
            "Prove",
            "Verify",
            "Check",
            "Using",
            "Calculate",
            "Find",
            "Determine",
            # Common contractions
            "Let's",
            "It's",
            "That's",
            "There's",
            "Here's",
            "What's",
            "Who's",
            "Where's",
            "When's",
            "How's",
            "We're",
            "They're",
            "You're",
            "Don't",
            "Doesn't",
            "Didn't",
            "Can't",
            "Won't",
            "Shouldn't",
            "Wouldn't",
            "Haven't",
            "Hasn't",
            "Hadn't",
            "Aren't",
            "Isn't",
            "Wasn't",
            "Weren't",
        }

        # Prose detection at column 1 OR after whitespace (for prose after part labels)
        # BUT NOT inside solution markers (** ... **) to avoid consuming closing **
        # AND NOT in section headers (lines containing ===)
        if value in prose_starters and not self._in_solution_marker:
            # Check if the rest of the line contains "===" (section header)
            temp_pos = self.pos
            while temp_pos < len(self.text) and self.text[temp_pos] != "\n":
                if (
                    temp_pos + 2 < len(self.text)
                    and self.text[temp_pos : temp_pos + 3] == "==="
                ):
                    # This is a section header, not prose
                    # Return as regular identifier
                    return Token(TokenType.IDENTIFIER, value, start_line, start_column)
                temp_pos += 1

            # Looks like prose, capture whole line
            text_start = start_pos

            while not self._at_end() and self._current_char() != "\n":
                self._advance()

            text_content = self.text[start_pos : self.pos]
            return Token(TokenType.TEXT, text_content, start_line, start_column)

        # Special handling for articles A/An - only treat as prose if followed
        # by common English word
        if start_column == 1 and value in ("A", "An"):
            # Peek ahead to check if this is an article or a type name
            # Article: "A function is..." or "An element is..."  # noqa: ERA001
            # Type name: "A -> B" or "A union B" (union is Z keyword, not prose)
            temp_pos = self.pos
            # Skip whitespace
            while temp_pos < len(self.text) and self.text[temp_pos] in " \t":
                temp_pos += 1
            # Check next word
            if temp_pos < len(self.text):
                next_char = self.text[temp_pos]
                # If next word starts with lowercase, check if it's a Z keyword
                if next_char.islower():
                    # Scan the next word
                    next_word_start = temp_pos
                    while temp_pos < len(self.text) and (
                        self.text[temp_pos].isalnum() or self.text[temp_pos] == "_"
                    ):
                        temp_pos += 1
                    next_word = self.text[next_word_start:temp_pos]

                    # Z keywords that shouldn't trigger prose mode
                    z_keywords = {
                        "land",
                        "lor",
                        "lnot",
                        "union",
                        "intersect",
                        "setminus",
                        "elem",
                        "notin",
                        "subset",
                        "subseteq",
                        "psubset",
                        "cross",
                        "dom",
                        "ran",
                        "inv",
                        "id",
                        "comp",
                        "shows",
                        "forall",
                        "exists",
                        "exists1",
                        "mu",
                        "lambda",
                        "given",
                        "axdef",
                        "schema",
                        "gendef",
                        "zed",
                        "syntax",
                        "where",
                        "end",
                        "if",
                        "then",
                        "else",
                        "otherwise",
                        "mod",
                        "defs",
                        "group",
                        "ungroup",
                    }

                    # If next word is NOT a Z keyword, treat as prose
                    if next_word not in z_keywords:
                        text_start = start_pos
                        while not self._at_end() and self._current_char() != "\n":
                            self._advance()
                        text_content = self.text[text_start : self.pos]
                        return Token(
                            TokenType.TEXT, text_content, start_line, start_column
                        )

        # Check for keywords using lookup tables (replaces ~40 if-statements)
        # This reduces cyclomatic complexity significantly
        if value in KEYWORD_TO_TOKEN:
            return Token(KEYWORD_TO_TOKEN[value], value, start_line, start_column)

        # Check for keyword aliases (subset/subseteq both map to SUBSET)
        if value in KEYWORD_ALIASES:
            return Token(KEYWORD_ALIASES[value], value, start_line, start_column)

        # Regular identifier (includes seq, seq1)
        return Token(TokenType.IDENTIFIER, value, start_line, start_column)

    def _scan_verbatim_block(
        self,
        keyword: str,
        start_line: int,
        start_column: int,
        *,
        keep_terminator: bool,
    ) -> str:
        """Slurp lines verbatim until a column-0 ``END`` line; return the body.

        Shared by ``B:`` (B-machine) and ``CODE:`` (general code fence) —
        the two differ only in whether the caller wants the literal
        terminator line folded into the body. Assumes the opening
        ``<keyword>:`` has already been consumed up to and including the
        colon; this method consumes the rest of that line, then the body.

        A line counts as the terminator only when it is exactly ``END``
        (no leading/trailing text) — ``END;``, ``END IF;`` and similar are
        ordinary body lines.
        """
        # Skip optional trailing whitespace/rest of the header line.
        while not self._at_end() and self._current_char() != "\n":
            self._advance()
        # Consume the newline that ends the header line, if present.
        if not self._at_end() and self._current_char() == "\n":
            self._advance()

        body_lines: list[str] = []
        found_end = False
        while not self._at_end():
            line_start = self.pos
            while not self._at_end() and self._current_char() != "\n":
                self._advance()
            raw_line = self.text[line_start : self.pos]
            if not self._at_end() and self._current_char() == "\n":
                self._advance()
            if raw_line == "END":
                found_end = True
                if keep_terminator:
                    body_lines.append(raw_line)
                break
            body_lines.append(raw_line)

        if not found_end:
            raise LexerError(
                f"{keyword}: block opened at line {start_line} has no closing END",
                start_line,
                start_column,
            )

        body = "\n".join(body_lines)
        # Reject a literal \end{verbatim} in the body: it would close the
        # generator's verbatim env early and let arbitrary LaTeX follow.
        # No in-band escape exists inside LaTeX verbatim; rejection is the
        # only safe posture (djb 2026-05-22 review).
        if "\\end{verbatim}" in body:
            raise LexerError(
                f"{keyword}: block at line {start_line} contains a literal "
                f"'\\end{{verbatim}}' which would prematurely terminate "
                f"the rendered verbatim environment",
                start_line,
                start_column,
            )
        return body

    def _scan_number(self, start_line: int, start_column: int) -> Token:
        """Scan number."""
        start_pos = self.pos
        while not self._at_end() and self._current_char().isdigit():
            self._advance()

        value = self.text[start_pos : self.pos]
        return Token(TokenType.NUMBER, value, start_line, start_column)

    def _scan_string_literal(self, start_line: int, start_column: int) -> Token:
        """Scan a single-quoted string literal, handling \\' escape sequences.

        The opening quote has already been identified as the current char.
        Raises LexerError for unterminated strings (newline or EOF before closing ').
        The token value carries the content with escape sequences resolved.
        """
        self._advance()  # consume opening '
        content: list[str] = []
        while True:
            if self._at_end() or self._current_char() == "\n":
                raise LexerError(
                    "Unterminated string literal",
                    start_line,
                    start_column,
                )
            ch = self._current_char()
            if ch == "\\" and self._peek_char() == "'":
                self._advance()  # consume backslash
                self._advance()  # consume escaped apostrophe
                content.append("'")
            elif ch == "'":
                self._advance()  # consume closing '
                break
            else:
                content.append(ch)
                self._advance()
        return Token(TokenType.STRING, "".join(content), start_line, start_column)
