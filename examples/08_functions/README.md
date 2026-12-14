# Functions

This directory contains examples covering functions and their types.

## Topics Covered

- Function types (partial, total, injective, surjective, bijective)
- Function application (`f x` or `f(x)`)
- Lambda expressions (`lambda`)
- Function composition (`o9`)
- Function override (`++`)
- Range operator (`..`)
- Higher-order functions
- Recursive function definitions

## Function Types

```text
f : X +-> Y      →  X ⇀ Y       [partial function]
f : X -> Y       →  X → Y       [total function]
f : X >-> Y      →  X ↣ Y       [total injection]
f : X -->> Y     →  X ↠ Y       [total surjection]
f : X >->> Y     →  X ⤖ Y       [total bijection]
f : X 77-> Y     →  X ⇸ Y       [finite partial function]
```

## Key Operations

```text
f x                      [same as f(x)]
f x y                    [apply f to x, then apply the result to y]
f(x, y)                  [apply f once to the pair (x, y)]
dom R                    [domain of R, also written dom(R)]
lambda x : N . x^2       [lambda expression]
f o9 g                   [composition: (f o9 g)(x) = g(f(x))]
f ++ g                   [override: g takes precedence on overlap]
1..10                    [range: {1, 2, ..., 10}]
```

## Important Notes

- **Application groups from the left**: `f x y` means `(f x) y`, not `f(x, y)`.
- **Application binds more tightly than addition**: `f x + y` adds `y` to
  the result. Use `f (x + y)` to pass the sum to `f`.
- **Type application**: Write `seq N` or `seq(N)` for sequences of natural
  numbers, and `P Person` or `P(Person)` for the power set of `Person`.
- **Composition vs nested application**:
  - `f o9 g` creates a function that applies `f` first, then `g`
  - `g(f(x))` computes a specific value (type: result type)

## Examples in This Directory

Browse the `.txt` files to see:

- Different function type declarations
- Lambda expression patterns
- Function composition techniques
- Higher-order function examples
- Recursive definitions with pattern matching

## See Also

- **docs/guides/USER_GUIDE.md** - Section "Functions"
- **docs/tutorials/08_sequences.md** - Detailed tutorial
- **Previous**: 07_relations/
- **Next**: 09_sequences/
