# Sets and Types

This directory contains examples covering sets, types, and set operations.

## Topics Covered

- Set literals and notation
- Set membership (`elem`, `notin`)
- Set relations (`subset`, `psubset`, `union`, `intersect`, set difference)
- Power sets (`P`, `P1`, `F`)
- Cardinality (`#`)
- Cartesian products (`cross`)
- Tuple construction and component selection
- Set comprehension
- Distributed union and intersection
- Standard sets (Z, N)

## Key Operators

```text
{1, 2, 3}            →  {1, 2, 3}       [set literal]
x elem A             →  x ∈ A           [membership]
A subset B           →  A ⊆ B           [subset]
A union B            →  A ∪ B           [union]
A intersect C        →  A ∩ C           [intersection]
P S                  →  P S             [power set]
# S                  →  # S             [cardinality]
A cross B            →  A × B           [Cartesian product]
{ x : N | x > 0 }    →  {x : ℕ | x > 0} [set comprehension]
```

## Examples in This Directory

Browse the `.txt` files to see:

- Basic set operations
- Set comprehension patterns
- Power set usage
- Cartesian products and tuples
- [Selecting components of pairs and triples](tuple_projections.txt)
- Strict vs non-strict subsets

## See Also

- **docs/guides/USER_GUIDE.md** - Section "Sets and Types"
- **docs/tutorials/03_sets_and_types.md** - Detailed tutorial
- **Previous**: 04_proof_trees/
- **Next**: 06_definitions/
