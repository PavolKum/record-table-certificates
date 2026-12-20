import Theorems
namespace Tape
set_option maxHeartbeats 4000000
set_option maxRecDepth 8192
def seed : State := (27, [2,1,3,2,1,3,1,2,3,2,3,1,2,1,3,1,1,1,1,1,1,1,1,2,1,1,1,1,1,1,1,1,3])
theorem seed_eq : stateAt 205 = seed := by decide +kernel

-- A finite input to the prefix model; this does not assert blank reachability.
-- Include the minimum debt forced by the part of the output crossing the cut.
def breaksPrediction (r : Nat) (s : State) (lo : Nat) : List Nat → Bool
  | [] => !(s.2.take 28 == expected s.1)
  | d :: ds =>
    let limit := if s.1 == r then 1 else original s.1
    decide (lo ≤ d) && decide (d ≤ limit) &&
    decide ((scan s.2 d).1 < 6) &&
    breaksPrediction r (step s d) (debt ((out s.2 d).drop 33)) ds

def challenges : List (Nat × List Nat) := [
  (3, [0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1, 0]),
  (4, [0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1]),
  (21, [0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1]),
  (22, [0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1]),
  (37, [1, 1, 1, 1, 1, 0, 1, 0, 0, 0, 1, 0, 0, 1, 1]),
  (39, [1, 1, 1, 1, 1, 0, 1, 0, 0, 0, 0, 0, 1, 0, 1]),
  (42, [0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1]),
  (50, [0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 0]),
  (55, [0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1]),
  (58, [0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 1]),
  (59, [0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1]),
  (79, [0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1]),
  (80, [0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1])]
def hasExample (r : Nat) : Bool :=
  if lock r then
    match challenges.lookup r with
    | none => false
    | some ds => breaksPrediction r seed 0 ds
  else true
theorem examples_checked :
    (List.range 89).all hasExample = true := by decide +kernel
theorem each_lock (r : Nat) (hr : r < 89) (hl : lock r = true) :
    ∃ ds, breaksPrediction r (stateAt 205) 0 ds = true := by
  have a := List.all_eq_true.mp examples_checked r (List.mem_range.mpr hr)
  rw [seed_eq]
  unfold hasExample at a
  rw [if_pos hl] at a
  split at a
  · contradiction
  · exact ⟨_, a⟩
#print axioms each_lock
end Tape
