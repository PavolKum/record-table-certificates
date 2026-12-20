import Tape
namespace Tape
set_option maxHeartbeats 1000000
set_option maxRecDepth 8192
theorem checked {s : State} (h : s ∈ states) (d : Nat)
    (ok : d ≤ ceiling s.1) :
    s.2.length = 33 ∧ s.2.take 28 = expected s.1 ∧
    (scan s.2 d).1 = guardAt s.1 ∧ (scan s.2 d).1 ≤ 3 ∧
    (scan (s.2.drop 28) d).1 ≤ 2 ∧
    (headWord (scan s.2 d).1).length = (if s.1 == 10 then 4 else 1) ∧
    step s d ∈ states := by
  have a := List.all_eq_true.mp certified s h
  simp only [checkState, Bool.and_eq_true, beq_iff_eq] at a
  obtain ⟨⟨hl, hp⟩, h0⟩ := a
  have he : checkEdge s d = true := by
    exact List.all_eq_true.mp h0 d (List.mem_range.mpr (by omega))
  simp only [checkEdge, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq,
    List.contains_iff] at he
  exact ⟨hl,hp,he.1.1.1.1,he.1.1.1.2,he.1.1.2,by simpa only [beq_iff_eq] using he.1.2,he.2⟩

theorem single (n : Nat) (hn : 205 ≤ n) (h : stateAt n ∈ states) (g : Gate n) :
    stateAt (n+1) ∈ states ∧
    (epoch n).take 28 = expected (n%89) ∧
    debt (epoch n) = guardAt (n%89) ∧ debt (epoch n) ≤ 3 ∧
    debt ((epoch n).drop 28) ≤ 2 ∧
    (epoch (n+1)).length = (epoch n).length + (if n%89 == 10 then 5 else 2) := by
  let p := (epoch n).take 33
  let q := (epoch n).drop 33
  have pq : p ++ q = epoch n := List.take_append_drop _ _
  obtain ⟨hl,hp,hg,h3,h2,hh,hs⟩ := checked h (debt q) g
  change p.length = 33 at hl
  change (headWord (scan p (debt q)).1).length = (if n%89 == 10 then 4 else 1) at hh
  have adv : epoch (n+1) = sweep (epoch n) := by
    cases n with
    | zero => omega
    | succ k => rfl
  have i : 28 ≤ p.length := by omega
  obtain ⟨e,tail,eq⟩ := split p q
  rw [pq] at e eq
  refine ⟨?_,?_,e.trans hg,e.symm ▸ h3,?_,?_⟩
  · have big : 33 ≤ (out p (debt q)).length := by rw [lengths, hl]; omega
    change ((n+1)%89,(epoch (n+1)).take 33) ∈ states
    rw [adv, eq, List.take_append_of_le_length big, ← Nat.mod_add_mod]
    exact hs
  · change p.take 28 = expected (n%89) at hp
    simpa only [p,List.take_take,show min 28 33 = 28 from rfl] using hp
  · rw [← pq, List.drop_append_of_le_length i, (split (p.drop 28) q).1]
    exact h2
  · rw [adv, sweep, List.length_append, lengths]
    change (headWord (debt (epoch n))).length + (epoch n).length + 1 = _
    rw [e,hh]
    split <;> omega

/-- Information known through n. No requirement about epochs after n. -/
def Through (n : Nat) : Prop := ∀ j, 205 ≤ j → j ≤ n → Gate j

theorem reached (n : Nat) (hn : 205 ≤ n) (hist : Through n) :
    stateAt n ∈ states := by
  induction hn with
  | refl => exact initOK
  | @step k hk ih =>
    have prev : Through k := fun j hj h => hist j hj (by omega)
    exact (single k hk (ih prev) (hist k hk (by omega))).1

/-- No sweep through n can be the first failing sweep under the gate. -/
theorem safe (n : Nat) (hist : Through n) : debt (epoch n) < 6 := by
  by_cases h : 205 ≤ n
  · have a := (single n h (reached n h hist) (hist n h (Nat.le_refl n))).2.2.2.1
    exact Nat.lt_of_le_of_lt a (by decide)
  · exact of_decide_eq_true (List.all_eq_true.mp early n (List.mem_range.mpr (by omega)))

/-- A halt must be preceded or accompanied by a concrete violation. -/
theorem necessary (n : Nat) (bad : 6 ≤ debt (epoch n)) :
    ∃ j, 205 ≤ j ∧ j ≤ n ∧ ceiling (j%89) < debt ((epoch j).drop 33) := by
  apply Classical.byContradiction
  intro h
  apply Nat.not_lt_of_ge bad (safe n ?_)
  intro j hj le
  exact Nat.le_of_not_gt (fun e => h ⟨j,hj,le,e⟩)

def Always : Prop := ∀ n, 205 ≤ n → Gate n

theorem quiet (h : Always) (n : Nat) (hn : 205 ≤ n) :
    debt ((epoch n).drop 28) ≤ 2 :=
  (single n hn (reached n hn (fun j hj _ => h j hj)) (h n hn)).2.2.2.2.1

theorem growth (h : Always) (n : Nat) (hn : 205 ≤ n) :
    (epoch n).length = 418 + 2 * (n - 205) + 3 * ((n + 78) / 89 - 3) := by
  induction hn with
  | refl => exact initLength
  | @step k hk ih =>
    have adv := (single k hk (reached k hk (fun j hj _ => h j hj)) (h k hk)).2.2.2.2.2
    rw [adv, ih]
    simp only [beq_iff_eq]
    clear adv ih h
    change 205 ≤ k at hk
    split <;> omega

theorem period (h : Always) (n : Nat) (hn : 205 ≤ n) :
    (epoch (n+89)).take 28 = (epoch n).take 28 ∧
    debt (epoch (n+89)) = debt (epoch n) ∧
    (epoch (n+89)).length = (epoch n).length + 181 := by
  have hn' : 205 ≤ n+89 := by omega
  have get (k : Nat) (hk : 205 ≤ k) := single k hk
    (reached k hk (fun j hj _ => h j hj)) (h k hk)
  have a := get n hn
  have b := get (n+89) hn'
  refine ⟨?_,?_,?_⟩
  · rw [b.2.1,a.2.1,Nat.add_mod_right]
  · rw [b.2.2.1,a.2.2.1,Nat.add_mod_right]
  · rw [growth h _ hn',growth h _ hn]
    omega

theorem safe_forever (h : Always) (n : Nat) : debt (epoch n) < 6 :=
  safe n (fun j hj _ => h j hj)

def OriginalGate : Prop := ∀ n, 205 ≤ n →
  debt ((epoch n).drop 33) ≤ original (n % 89)
theorem relax (h : OriginalGate) : Always := by
  intro n hn
  have le : original (n%89) ≤ ceiling (n%89) := of_decide_eq_true
    (List.all_eq_true.mp wider _ (List.mem_range.mpr (Nat.mod_lt n (by decide))))
  exact Nat.le_trans (h n hn) le

#print axioms necessary
#print axioms quiet
#print axioms period
#print axioms safe_forever
end Tape
