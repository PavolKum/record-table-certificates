# Open claims, not submitted

Three things we worked out and have not sent to anyone yet. For each one: what we think is true, how well it has
been checked, and what is still missing. Listed 13 December 2026.

This page is a dated note, not an announcement. We have not searched properly for earlier work, so any of these
may already be known.

| | In one line | How well checked |
|---|---|---|
| 1 | A route from 2012 can be shortened by 0.3% at the very most | **Checked twice**, by two separate programs |
| 2 | The best 13-number sorter needs a different first move to get any smaller | **Checked once**, by one computer search |
| 3 | Finding the middle of 17 takes at least 30 comparisons, not 29 | **Argued on paper**, read twice |

## 1. A route from 2012 that can barely be improved

A machine has to visit 104,814 points on a computer chip and come back to the start. The shortest route anyone
has found is 251,342 units long, and it has stood since 2012.

We show that **no route can be shorter than 250,590**. So at most 752 units are left to save, about 0.3%.

- **Checked:** by two programs written separately, which agree to the last digit.
- **Missing:** nobody has yet looked for an earlier published limit.
- **What it does not say:** that a shorter route exists. It only says how little room is left.

## 2. Sorting 13 numbers: the best design needs a new opening

A sorting network sorts numbers with a fixed list of "compare these two and swap if needed" steps. Steps that do
not touch the same numbers can run at the same time, as one round. For 13 numbers the best design that finishes
in nine rounds uses 46 steps. Whether 45 is possible is an open question.

We show that **45 is impossible if you keep that design's first three rounds**. Anyone looking for a 45-step
design has to start differently.

- **Checked:** by one exhaustive computer search. The same search does find the known 46-step design, which shows
  it can find answers when they exist.
- **Missing:** a second, independent run of the search.
- **What it does not say:** that 45 is impossible in general. Designs with other openings are untested.

## 3. The middle of 17 takes at least 30 comparisons

Seventeen players, all of different strength. You may only ask "which of these two is stronger?". How many
questions do you need, in the worst case, to be sure who the middle player is? The published answer is "between
29 and 31".

We show that **29 is not enough**, which leaves 30 or 31.

- **Checked:** a half-page argument, read through twice. No program has checked it.
- **Missing:** it is simple enough that it is probably known already. We have not found where.

## For specialists

1. Instance `sra104815`, Waterloo VLSI collection, rounded Euclidean distances. The certificate is a set of
   integer city prices plus charged subset and odd-cut inequalities, summed over any tour; checking it needs only
   integer arithmetic. SHA-256 of the certificate archive:
   `0382df4f392be3368d051856d7c0e20d95e6f4c652126851115ef6991031c202`. The Waterloo page lists no lower bound.
2. Reference: the 13-input, 46-comparator, 9-layer network on Bert Dobbelaere's list; standard comparators, fixed
   output order. Fixed layers: `(0,11) (1,7) (2,4) (3,5) (8,9) (10,12)`, `(0,2) (3,6) (4,12) (5,7) (8,10)`,
   `(0,8) (1,3) (2,5) (4,9) (6,11) (7,12)`. They leave 314 binary patterns and 128,945 possible fourth layers;
   each was excluded by a cost bound or searched to the end without a 45-comparator completion. No formal
   certificate.
3. Deterministic worst-case selection. Let the first compared pair of any median-of-17 method be two imaginary
   players, one below and one above everyone. That comparison is free, and each imaginary player must also meet
   a real one, or the answer could be shifted. A 29-comparison method would then find the median of 15 in 26,
   against the known minimum of 27.

## Who made this

Code and proofs were produced and checked by AI systems. Directed by Pavol Kumorovitz.
