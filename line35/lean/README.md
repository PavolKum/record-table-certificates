# Line 35 in Lean 4

Machine `1RB2LA4RA1LA3LA_0LA3RB3LB2RB---`. This is a conditional nonhalting proof and an unconditional necessary condition for halting. **Whether the blank trajectory satisfies the condition forever is open.**

## What to check first

[Raw.lean](Raw.lean) defines the nine instructions directly. `blank` has control A, current symbol 0 and implicit zeros on both sides. `Halted` means control B reading 4, the undefined instruction. The executable transition function treats halted configurations as absorbing. The number of raw instructions and the epoch number are different clocks.

At epoch n the head in A scans a blank just left of a finite word. Discard its first 33 digits. Scan the rest from right to left, starting at zero. Digit 2 adds one, 1 subtracts one down to a minimum of zero, and 3 does nothing. Call the result the reading. The original rule from epoch 205 limits the reading to one, and requires zero when n modulo 89 is in

    3  4  21  22  37  39  42  50  55  58  59  79  80

The relaxed rule `ceiling` in [Tape.lean](Tape.lean) retains all 13 zeros and raises the limit in 31 other phases. Of the 89 phases, 45 allow up to one, 24 up to two, six up to three and one up to five. This is one sufficient choice. There is no claim of global optimality.

## Theorems

- **Tape.Raw.first_obstruction** has no gate assumption. If the machine is halted after k instructions then at some t strictly less than k it was at the start of an actual epoch j ≥ 205. The relaxed rule held through j−1 and fails at j. The state at j belongs to the certified table. In particular the implication cannot be satisfied solely by a fictitious word after the machine has stopped.
- **Tape.Raw.nonhalting** proves that if the relaxed rule always holds then the machine never reaches B4 from blank. **Tape.Raw.original_nonhalting** uses the original rule. These are implications. There is no unconditional proof of `Tape.Always`.
- **Tape.period** proves under the relaxed rule that for every n ≥ 205 the first 28 cells and the guard reading agree at n and n+89, and 181 cells have been added. **Tape.growth** gives the exact length at each phase. **Tape.quiet** bounds the reading at cell 28 by two.
- **Tape.each_lock** tests the original rule. Dropping any one of the 13 required zeros permits a finite input sequence breaking the 28-cell prediction in the prefix model. This does not imply a halt or assert those sequences occur on blank.

## Proof structure

1. [Tape.lean](Tape.lean) gives a total sweep recurrence, starting with the empty word then the single 2. Its continuation after failure is only a convention. It proves splitting the word is sound and checks the initial segment, the 270 candidate states and all allowed transitions by kernel reduction. The finite data are included explicitly. No generated table is trusted without checking.
2. [Theorems.lean](Theorems.lean) uses induction to lift the finite check to all epochs. A state consists of the residue and 33 digits. The portion farther right enters the local update through its reading.
3. [Raw.lean](Raw.lean) proves that each successful sweep is a positive number of literal instructions. The outward pass maintains a stack of marked openings, the return pass compares neighbouring marks, and the proof covers all six successful guard cases. Progress and absorption rule out a hidden halt between epoch boundaries.
4. [Challenge.lean](Challenge.lean) checks a short adverse reading sequence for each original zero constraint. [Controls.lean](Controls.lean) checks the blank start, the word after 807 instructions, a positive halting control, state counts, and rejection of an invalid prefix.

The mathematical background is the [published Line 35 sweep analysis](https://github.com/valu42/busycoqtesting/blob/master/research/bb2x5/line35-guard-stream.md). The raw instruction bridge is proved within this development. No public project code is imported.

## Replay

The [census audit](audit.log) found zero violations in 499,796 readings from epoch 205 through 500,000 inclusive. Of these, 415,559 were zero and 84,237 were one. The final length was 1,016,853 cells. This is finite evidence for the original rule. The stronger limits are useful even though the larger inputs have not been needed in this sample.

Use Lean 4.24.0 and its bundled Std library. From this directory in PowerShell 7 run `pwsh -File Check.ps1`. A standalone compiler can be selected with `-Compiler` followed by its absolute path. Alternatively set LEAN_PATH to the source directory, then run `lean -j1 -s 65536 -o NAME.olean NAME.lean` for Tape, Theorems, Raw, Challenge and Controls in order. Allow a few minutes and several GB of temporary memory for kernel evaluation.

The archived [verification log](verification.log) lists the dependencies of the final results. The only reported axioms are the standard Lean principles propext, Classical.choice and Quot.sound. The finite checks use `decide +kernel`. No admitted proof, project-specific axiom, external oracle or native decision procedure is required.

The empirical census is separate. Its result has no role in the Lean proof. Run `pwsh -File Census.ps1` from `line35/lean` with Python and MinGW g++ on PATH. It regenerates the first 500,000 epochs in four segments, cross-checks two saved full words and writes local checkpoints. The original audit also compared every prefix and reading through epoch 100,000 with a separate scalar emulator. That optional large baseline file is not bundled.

The supplemental Python test `replay_limits.py` checks the 89 finite sequences in `challenges.json`. Raising one relaxed limit by one, holding the others fixed, admits a prefix-model sequence that breaks the 28-cell prediction (87 cases) or the bound on the reading at cell 28 (2 cases). This is a separate computational result. Neither loss of a prediction means a halt. The Lean proof of `each_lock` handles the 13 original restrictions.
