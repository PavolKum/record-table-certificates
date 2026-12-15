# Certificates for two public benchmark tables

Proofs and better solutions for two public benchmark tables. Submitted to the table keepers on 13 December 2026, awaiting their confirmation.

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

## What this is

- **Keplerian TSP** (ESA benchmark): a travelling salesman problem among moving bodies, asteroids and Jupiter's moons. Four of the six instances now carry a proof that no cheaper route exists on the benchmark's time grid. The two largest get a cheaper route and a higher proven floor.
- **RobinX travel, mirrored rows**: season schedules that keep total team travel low, where the second half of the season mirrors the first. All 40 mirrored rows get a schedule 13 to 30 percent below the listed best.
- **Everything here can be checked by a program**: the schedules by the table's own online validator, the routes and proofs by the verifiers in `ktsp/`.

## What to keep in mind

- Both results are submitted, not yet confirmed by the table keepers.
- A [second, independently written verifier](ktsp-40-replay/README.md) shows that **no other route can beat or tie** either 40-asteroid tour on its time grid. This supplement came after the original submission.
- The four 40-team schedules rest on our own checks only.

The tables as sent, the method, the limits and how to check a file yourself: **[DETAIL.md](DETAIL.md)**

## Open claims, not submitted

Three more results that we have worked out and not sent to anyone yet:

- **A chip route from 2012** can barely be shortened any further.
- **The best 13-number sorter** needs a different opening to get any smaller.
- **Finding the middle of 17** takes more comparisons than the published minimum.

What each one says, how well it has been checked and what is still missing: **[OPEN-CLAIMS.md](OPEN-CLAIMS.md)**

## Who made this

Code and proofs were produced and checked by AI systems. Directed by Pavol Kumorovitz.

Licence: the programs (verifiers and checkers) are under the MIT licence, see `LICENSE`; the data files (tours, bounds, certificates, solution files, tables) are under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
