Keplerian TSP: tours, certificates and checkers (networks of Zenodo record 14850862)

Layout after unpacking:
  tours/         one tour per open instance, .sol format of the benchmark page plus "c" comment lines
  certificates/  hints for the exact verifiers (numpy .npz). Hints only: they steer the search, and any values
                 give a valid bound in exact arithmetic (1e-6 margin for rounding).
  lower_bounds/  Lagrangian multipliers; check/check_lb.py recomputes each bound itself
  check/         check.py (tour value from the network file), check_lb.py, pins.json (SHA-256 of the 35 network
                 files as downloaded from the Zenodo record)
  verifier_1/    verify.py + kcore.py: proves "no tour costs less than C" by an exact forward search on the
                 shortest-path closure W* of the network (waiting is free), pruned with bounds built from the hints
  verifier_2/    verify_cert.py: a second, separately written verifier, for the two 20-body instances. The two
                 40-body optimality proofs rest on verifier_1 alone: a further separately written checker re-costs
                 both 40-body tours but its bound is too weak to re-prove either optimum.
  verifier_3/    verify1.py + k1core.py: verifier_1 adapted to asteroids_80_81 (k = n + 1, so every transfer
                 lasts one step; 128-bit body sets). Written by the same process as verifier_1; it is the only
                 program that has replayed the 80_81 floor.
Put the .ektsp files in data/networks/ next to these folders. Python 3 with numpy, numba, pyarrow.
Paths are relative to the unpacked folder; KTSP_ROOT and KCHECK_CACHE override them. Delete verifier_1/cache
and verifier_3/cache before a replay you want to rely on: the closure is then rebuilt from the pinned network.
Every verifier prints a VERDICT line; read it, not the exit code (exit 0 also on REJECT; 2 = state cap).

Commands (from the unpacked folder). "below" must print "no tour below cutoff"; "above" must REJECT and print
the tour (the check can fail).
  python check/check.py tours/asteroids_40_161.sol            (and the other five tours)
  python check/check_lb.py lower_bounds/asteroids_80_161.lb     -> 1005135.51
  python check/check_lb.py lower_bounds/asteroids_80_81.lb      -> 1349926.75 (older, weaker floor)
  jovianmoons_20_161  below: python verifier_1/verify.py jovianmoons_20_161 certificates/jovianmoons_20_161.cert.npz 44340.5010
                      above: same with 44340.5020
  asteroids_20_161    below: python verifier_1/verify.py asteroids_20_161 certificates/asteroids_20_161.cert.npz 91631.0350
                      above: same with 91631.0360
                      second verifier: python verifier_2/verify_cert.py jovian20  /  asteroids20
  asteroids_40_161    below: python verifier_1/verify.py asteroids_40_161 certificates/asteroids_40_161.cert.npz 306598.4556 --rounds last --maxstates 80000 --lmax 48
                      above: same with 306598.4557   (tour value 306598.455644)
  asteroids_40_81     below: python verifier_1/verify.py asteroids_40_81 certificates/asteroids_40_81.cert.npz 316527.10 --rounds 20,22 --maxstates 3000000
                      above: same with 316600         (tour value 316527.108401; the floor 316527.10 is 0.0085 below it)
  asteroids_80_81     floor: python verifier_3/verify1.py asteroids_80_81 certificates/asteroids_80_81.cert.npz 1420000 --lmax 768 --maxstates 150000
  Planted cheaper tour (verifier_1 --plant D builds a tour in the body order given by the environment variable
  PLANT_ORDER, then lowers one hop of it in the closure so that it costs D less than the optimum; the search
  must find it). Below, PLANT_ORDER is the optimal tour's own body order, so the planted tour is that tour made
  1.0 cheaper. Without PLANT_ORDER the program swaps two bodies of the tour instead; on asteroids_40_161 that
  plant needs more states than the cap and ends "STATE CAP EXCEEDED: UNVERIFIED" (no verdict, not a pass).
    1. copy tours/asteroids_40_161.sol to results/asteroids_40_161.x.sol (the plant reads the tour from there)
    2. set the variable (one line):
       PLANT_ORDER=26,7,28,19,24,29,5,10,9,4,27,8,25,12,1,15,32,2,33,37,31,21,14,22,11,17,13,39,3,34,16,36,18,6,30,35,23,38,20
       (sh: export PLANT_ORDER=...   PowerShell: $env:PLANT_ORDER="..."   cmd: set PLANT_ORDER=...)
    3. python verifier_1/verify.py asteroids_40_161 certificates/asteroids_40_161.cert.npz 306598.4556 --rounds last --maxstates 80000 --lmax 48 --plant 1.0
       expected: "VERDICT: REJECT cutoff 306598.455600: 1 tour(s) below it, best 306597.455644"

Run with: Python 3.14.3, numpy 2.4.6, numba 0.66.0, pyarrow 24.0.0 (Windows, one core per run, 13 Dec 2026).
Measured wall time and peak memory per replay (closure already built unless stated):
  check.py, each tour                   1-11 s, up to 0.9 GB
  check_lb.py 80_161 / 80_81             10 s, 2.0 GB  /  3 s, 1.0 GB
  20-body below / above (verifier_1)     11-14 s, 1.1 GB, closure included
  verifier_2 jovian20 / asteroids20      26-29 s, 1.1 GB
  asteroids_40_161 below / above / plant 59-82 s, 1.1 GB
  asteroids_40_81 below / above          81-103 s, 0.5 GB (closure 7-55 s, 1.1 GB, on first use)
  asteroids_80_81 floor (verifier_3)     33 s, 2.7 GB
The shortest-path closure of asteroids_40_161 is NOT in this zip (2 x 332 MB). Building it on first use needs
about 4 GB of memory (a 3 GB cap killed it at 3.8 GB). Our replays used a cache whose files hash to
  verifier_1/cache/asteroids_40_161.w.npy      sha256 49795353520cda753f3e93e89c1e765d473be7786a1f6a3f0a1a880b56964bfe
  verifier_1/cache/asteroids_40_161.wstar.npy  sha256 5abecdb7f29e2304001ecf5417de316b507fe0803cf7a2cd6e45fdbf1de17463
and a separate rebuild from the pinned network gave identical files. To rebuild and compare:
  python -c "import sys; sys.path.insert(0, 'verifier_1'); import kcore; kcore.get('asteroids_40_161')"
  then compare the SHA-256 of the two files above.
The verifier files differ from the versions that were run only in the path lines listed in MANIFEST.txt.
