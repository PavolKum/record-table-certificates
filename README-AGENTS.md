# Record tables · Full guide for agents and readers

[One-minute overview](README.md) · [Eight-card story](https://pavolkum.github.io/record-table-certificates/)

Better answers to open benchmark problems, each with a file a program can check. Two results are **submitted**
to the table keepers; three more are **held** as open claims.

**[Submitted results in detail](DETAIL.md)** · **[Open claims](OPEN-CLAIMS.md)**

**[Line 35 in Lean 4](line35/lean/README.md)** · A conditional nonhalting proof for a two-state, five-symbol Turing machine. Whether the blank run satisfies the condition forever remains open.

## Submitted on 13 December 2026, awaiting confirmation

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/ktsp-dark.svg">
  <img src="assets/ktsp-light.svg" alt="Keplerian TSP: 4 of 6 open instances proven optimal. For each instance, a grey range from the published floor to the published route, and what is known now: a point for the four proven instances, a narrower range for the two largest." width="820">
</picture>

<sub>Each row is one instance of the benchmark. For the two 20-body rows the route was already published; the proof is what is new.</sub>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/robinx-dark.svg">
  <img src="assets/robinx-light.svg" alt="RobinX travel, mirrored: 40 of 40 rows below the listed best, by 13 to 30 percent. One dot per row, by league size; 36 are confirmed by the table's own online validator, 4 by our own checks only." width="820">
</picture>

<sub>Each dot is one row of the table: one league size and one distance pattern.</sub>

- **Keplerian TSP** (ESA benchmark): a travelling salesman problem among moving bodies, asteroids and Jupiter's moons. Four of the six instances now carry a proof that no cheaper route exists on the benchmark's time grid. The two largest get a cheaper route and a higher proven floor.
- **RobinX travel, mirrored rows**: season schedules that keep total team travel low, where the second half of the season mirrors the first. All 40 mirrored rows get a schedule 13 to 30 percent below the listed best.
- **Both can be checked by a program**: the schedules by the table's own online validator, the routes and proofs by the verifiers in `ktsp/`.

## Held, not submitted

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/claims-dark.svg">
  <img src="assets/claims-light.svg" alt="Three open claims. Chip tour: the best route of 251,342 can be shortened by at most 153 units, about 0.06 percent, to no less than 251,189, checked three ways. 13-number sorter: 46 steps are needed with the best design's opening, checked once. Middle of 17: 29 comparisons are ruled out, leaving 30 or 31, argued on paper." width="820">
</picture>

<sub>Each row is one open question: the grey bar is where the answer could lie before, the blue is what we show now.</sub>

- **Chip tour**: a route from 2012 through 104,814 points can be shortened by at most 153 units, about 0.06%.
- **13-number sorter**: the best design needs a different opening to get any smaller.
- **Middle of 17**: finding it takes at least 30 comparisons, not 29.

What each one means in plain words, how well it was checked and what is missing: **[OPEN-CLAIMS.md](OPEN-CLAIMS.md)**

## What to keep in mind

- Both submitted results are not yet confirmed by the table keepers.
- The two 40-asteroid proofs were replayed by a second, independent program ([replay](ktsp-40-replay/README.md)), added after the submission. The four 40-team schedules rest on our own checks only.
- The open claims are a dated note, not an announcement: earlier work has not been searched properly.

## Pages

| Page | What is on it |
|---|---|
| [DETAIL.md](DETAIL.md) | The submitted tables as sent, the method, the limits, and how to check a file yourself |
| [OPEN-CLAIMS.md](OPEN-CLAIMS.md) | The three open claims, each with its check and what is still missing |
| [`ktsp/`](ktsp/) | Routes, proofs and verifiers for the Keplerian TSP |
| [`ktsp-40-replay/`](ktsp-40-replay/) | The second, independent replay of the two 40-asteroid proofs |
| [`chip/`](chip/) | The proof file for the chip-tour limit of 251,189, with its checker |
| [`robinx/`](robinx/) | The 40 schedules and the table for RobinX |
| [`line35/lean/`](line35/lean/README.md) | Lean proof, machine instructions and a separate computational check through 500,000 epochs |

## Who made this

Code and proofs were produced and checked by AI systems. Directed by Pavol Kumorovitz.

Licence: the programs (verifiers and checkers) are under the MIT licence, see `LICENSE`; the data files (tours, bounds, certificates, solution files, tables) are under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
