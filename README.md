# Certificates for two public benchmark tables

- **Keplerian TSP: 4 of 6 open instances proven optimal.** The other 2 get a better tour and a better bound than published.
- **RobinX travel, mirrored rows: 40 of 40 below the listed best,** by 13 to 30 percent; 36 confirmed by the table's own online validator.

Status: both results were submitted to the table keepers on 13 December 2026 and are awaiting their confirmation.

Files: `ktsp/` (tours, bounds, certificates, verifiers) and `robinx/` (40 solution files and `table.csv`). Detail below.

## Detail

### Keplerian TSP (ESA benchmark)

The table as sent:

```
Instance            Pub. tour   Pub. bound    Our tour   Our bound   Status
jovianmoons_20_161    44340.50    38737.21    44340.50   = tour      optimal, two programs
asteroids_20_161      91631.03    70628.46    91631.04   = tour      optimal, two programs
asteroids_40_81      316923.28   265034.09   316527.11   316527.10   optimal, one verifier
asteroids_40_161     312500.91   224816.16   306598.46   = tour      optimal, one verifier
asteroids_80_81     1557280.92  1236138.36  1501532.08  1420000.00   better tour and bound
asteroids_80_161    1420767.83   762357.31  1255858.47  1005135.51   better tour and bound
```

What "optimal" means here: optimal on the benchmark's time grid. "= tour" means the bound is within 0.001 of the tour (0.005 for the second jovianmoons program).

From the email, verbatim:

> Published: best of project page and arXiv:2605.00010 Table 4. Optimal: on the time grid; "= tour": within 0.001 (second jovianmoons program: 0.005). The 20-body values are yours; we add only the proofs. Our asteroids_20_161 tour sums to 91631.0354 against Table 4's 91631.03; we take it to be your tour, please correct us. We found no better published values (search not exhaustive).

> Checks: an exact verifier searches all tours below a cutoff; above each optimal value it finds the tour, just below none, and it finds a planted cheaper tour. A separately written verifier confirms only the 20-body rows. One program has replayed the asteroids_80_81 bound.

> Method: adapted Soulignac column generation (arXiv:2608.26360) on the shortest-path closure (waiting is free) for the four proofs; local search for the 80-body tours; Lagrangian relaxation for both 80-body bounds, plus bounded exact search for asteroids_80_81.

What rests on what:

- jovianmoons_20_161, asteroids_20_161: two separately written programs. The tours are the published ones; only the proofs are new.
- asteroids_40_81, asteroids_40_161: one verifier.
- asteroids_80_81 bound: replayed by one program.

To check a file yourself: follow the commands in `ktsp/README.txt` (network files from the benchmark, Python 3 with numpy, numba, pyarrow). `ktsp/MANIFEST.txt` lists the SHA-256 of every file.

### RobinX travel, mirrored rows

The table as sent:

```
Instance         Teams  Listed best  New value  Change  Status
CIRC22_Mirrored     22         2880       2400  -16.7%  official validator
GAL22_Mirrored      22        40580      35330  -12.9%  official validator
INCR22_Mirrored     22        39440      34438  -12.7%  official validator
LINE22_Mirrored     22         3654       3016  -17.5%  official validator
CIRC24_Mirrored     24         3782       3030  -19.9%  official validator
GAL24_Mirrored      24        53125      44839  -15.6%  official validator
INCR24_Mirrored     24        57548      45476  -21.0%  official validator
LINE24_Mirrored     24         4720       3808  -19.3%  official validator
CIRC26_Mirrored     26         4848       3888  -19.8%  official validator
GAL26_Mirrored      26        69429      58372  -15.9%  official validator
INCR26_Mirrored     26        79236      64800  -18.2%  official validator
LINE26_Mirrored     26         6228       4998  -19.7%  official validator
CIRC28_Mirrored     28         6206       4674  -24.7%  official validator
GAL28_Mirrored      28        91776      76487  -16.7%  official validator
INCR28_Mirrored     28       107590      83700  -22.2%  official validator
LINE28_Mirrored     28         7760       5956  -23.2%  official validator
CIRC30_Mirrored     30         7260       5666  -22.0%  official validator
GAL30_Mirrored      30       119574      94837  -20.7%  official validator
INCR30_Mirrored     30       150614     109352  -27.4%  official validator
LINE30_Mirrored     30         9978       7252  -27.3%  official validator
CIRC32_Mirrored     32         9182       6936  -24.5%  official validator
GAL32_Mirrored      32       144757     117171  -19.1%  official validator
INCR32_Mirrored     32       188146     143916  -23.5%  official validator
LINE32_Mirrored     32        11704       8928  -23.7%  official validator
CIRC34_Mirrored     34        11118       8098  -27.2%  official validator
GAL34_Mirrored      34       177970     144748  -18.7%  official validator
INCR34_Mirrored     34       237446     181626  -23.5%  official validator
LINE34_Mirrored     34        14166      10398  -26.6%  official validator
CIRC36_Mirrored     36        13182       9436  -28.4%  official validator
GAL36_Mirrored      36       215448     168574  -21.8%  official validator
INCR36_Mirrored     36       298032     219984  -26.2%  official validator
LINE36_Mirrored     36        16526      12086  -26.9%  official validator
CIRC38_Mirrored     38        14824      11254  -24.1%  official validator
GAL38_Mirrored      38       277166     205448  -25.9%  official validator
INCR38_Mirrored     38       362180     276190  -23.7%  official validator
LINE38_Mirrored     38        18972      14428  -24.0%  official validator
CIRC40_Mirrored     40        18218      12754  -30.0%  local check only
GAL40_Mirrored      40       314847     245424  -22.0%  local check only
INCR40_Mirrored     40       461660     337126  -27.0%  local check only
LINE40_Mirrored     40        23528      16408  -30.3%  local check only
```

From the email, verbatim:

> We found no lower published mirrored values (search not exhaustive).

> Checks: every file passes two independently written local checkers. The online validator confirms the 36 mirrored rows with 38 teams or fewer (infeasibility 0, same objective). For CIRC40_Mirrored its reply has no result after the banner, also for the listed 18218 solution from your repository (the tempnam() notice from robinx.php line 43 appears in every reply, small instances too). So the 4 mirrored rows with 40 teams rest on the local checks.

> Method: simulated annealing that stays on a circle-method timetable, with the team order started from a short tour through the venues. One move uses mirroring: each opponent appears once per half, so one team's whole home/away pattern on the fixed timetable can be re-optimised exactly by a small dynamic program. Most of the gain comes from staying on the circle timetable, not from that move. All rows come from the same program, each run 20 or 100 seconds on one core.

What rests on what:

- 36 rows with 38 teams or fewer: the table's online validator and two local checkers.
- 4 rows with 40 teams (CIRC40, GAL40, INCR40, LINE40 Mirrored): the two local checkers only.

To check a file yourself: upload it from `robinx/solutions/` to the table's public online validator and compare the infeasibility and objective it reports with the file. `robinx/table.csv` maps each row to its file.

## Who made this

Code and proofs were produced and checked by AI systems. Directed by Pavol Kumorovitz.

Licence: the programs (verifiers and checkers) are under the MIT licence, see `LICENSE`; the data files (tours, bounds, certificates, solution files, tables) are under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
