import Raw
import Challenge
namespace Tape
open Raw
-- Concrete controls for the encoding, independent of the graph proof.
example : run 3 blank = start [2] := by decide +kernel
example : run 807 blank = start [1,3,1,1,1,2,3,1,1,2,1,1,1,3,1,1,1,1,1,1,1,1,2,1,1,3,1,1,2] := by
  decide +kernel
example : tick ⟨Control.B, [], 4, []⟩ = ⟨Control.B, [], 4, []⟩ := rfl
example : checkState (27, []) = false := by decide +kernel
example : states.length = 270 := by decide +kernel
example : ((List.range 89).filter (fun i => decide (original i < ceiling i))).length = 31 := by
  decide +kernel
-- A starting word with six unmatched closings really does reach B4.
example : Halted (run 100 (start [2,2,2,2,2,2])) := by
  unfold Halted
  decide +kernel
#check Raw.first_obstruction
#check Raw.nonhalting
#check period
#print axioms Raw.first_obstruction
#print axioms Raw.original_nonhalting
#print axioms Raw.nonhalting
#print axioms each_lock
#print axioms period
end Tape
