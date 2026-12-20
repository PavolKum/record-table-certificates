import Theorems
namespace Tape
namespace Raw
set_option maxHeartbeats 1500000
set_option maxRecDepth 8192
inductive Control where | A | B deriving DecidableEq, Repr
open Control
structure Cfg where
  q : Control
  l : Word
  x : Nat
  r : Word
  deriving DecidableEq, Repr

-- Nearest neighbour first. Empty lists supply zeros. B4 is absorbing.
def L (q : Control) (l : Word) (x : Nat) (r : Word) : Cfg :=
  ⟨q, l.tail, l.headD 0, if x == 0 && r.isEmpty then [] else x::r⟩
def R (q : Control) (l : Word) (x : Nat) (r : Word) : Cfg :=
  ⟨q, x::l, r.headD 0, r.tail⟩
def tick : Cfg → Cfg
  | ⟨A,l,0,r⟩ => R B l 1 r
  | ⟨A,l,1,r⟩ => L A l 2 r
  | ⟨A,l,2,r⟩ => R A l 4 r
  | ⟨A,l,3,r⟩ => L A l 1 r
  | ⟨A,l,4,r⟩ => L A l 3 r
  | ⟨B,l,0,r⟩ => L A l 0 r
  | ⟨B,l,1,r⟩ => R B l 3 r
  | ⟨B,l,2,r⟩ => L B l 3 r
  | ⟨B,l,3,r⟩ => R B l 2 r
  | c => c
def run : Nat → Cfg → Cfg
  | 0,c => c
  | n+1,c => run n (tick c)
def Reaches (a b : Cfg) : Prop := ∃ n, run n a = b
theorem add (a b : Nat) (c : Cfg) : run (a+b) c = run b (run a c) := by
  induction a generalizing c with
  | zero => simp [run]
  | succ a ih => rw [Nat.succ_add,run,run,ih]
theorem Reaches.trans {a b c} (h : Reaches a b) (g : Reaches b c) : Reaches a c := by
  obtain ⟨n,rfl⟩ := h
  obtain ⟨m,rfl⟩ := g
  exact ⟨n+m,add n m a⟩
def start (w : Word) : Cfg := ⟨A,[],0,w⟩
def go (l w : Word) : Cfg := ⟨B,l,w.headD 0,w.tail⟩
def pop (l r : Word) : Cfg := ⟨B,l.tail,l.headD 0,r⟩
def back (l r : Word) : Cfg := ⟨A,l.tail,l.headD 0,r⟩

def sentinel : Nat → Word
  | 0 => [1]
  | 1 => [3]
  | 2 => [2]
  | 3 => [2,1,4,3]
  | 4 => [2,3,4,3]
  | _ => [2,2,4,3]
def marks (bs : List Bool) (l : Word) := bs.foldl (fun w b => (if b then 3 else 2) :: w) l
def stack (p : Word) (d : Nat) :=
  marks (scan p d).2 (sentinel (scan p d).1)
theorem pulse (g : Nat) (r : Word) (h : g < 5) :
    Reaches (pop (sentinel g) r) (go (sentinel (g+1)) r) := by
  have : g=0 ∨ g=1 ∨ g=2 ∨ g=3 ∨ g=4 := by omega
  rcases this with rfl|rfl|rfl|rfl|rfl
  · exact ⟨1,rfl⟩
  · exact ⟨1,rfl⟩
  · exact ⟨13,rfl⟩
  · exact ⟨3,rfl⟩
  · exact ⟨3,rfl⟩

def token (x : Bool) : Nat := if x then 1 else 3
def cmp (x y : Bool) : Nat := if x==y then 1 else if y then 2 else 3
theorem finish (g : Nat) (x : Bool) (r : Word) (h : g < 6) :
    Reaches (back (sentinel g) (token x::r))
      (start (headWord g ++ cmp (decide (g<2)) x :: r)) := by
  have : g=0 ∨ g=1 ∨ g=2 ∨ g=3 ∨ g=4 ∨ g=5 := by omega
  rcases this with rfl|rfl|rfl|rfl|rfl|rfl <;> cases x <;>
    first | exact ⟨1,rfl⟩ | exact ⟨3,rfl⟩ | exact ⟨6,rfl⟩ | exact ⟨8,rfl⟩

def Valid (w : Word) := ∀ a ∈ w, a=1 ∨ a=2 ∨ a=3
theorem snoc (p : Word) (x d : Nat) :
    stack (p++[x]) d = (if x == 1 && d == 0 then 3 else 2) ::
      stack p (if x == 2 then d+1 else if x == 1 then d-1 else d) := by
  simp [stack,scan_split,scan,marks]

theorem through2 {l k : Word} (r : Word)
    (ih : Reaches (pop l (3::r)) (go k (3::r))) :
    Reaches (pop (2::l) r) (go (2::k) r) := by
  apply Reaches.trans (b := pop l (3::r)) (show Reaches _ _ from ⟨1,rfl⟩)
  exact ih.trans ⟨1,rfl⟩

theorem snocInd {α : Type} {motive : List α → Prop} (p : List α) (nil : motive [])
    (append_singleton : ∀ p x, motive p → motive (p++[x])) : motive p := by
  have f : ∀ q : List α, motive q.reverse := by
    intro q
    induction q with
    | nil => exact nil
    | cons x q ih => rw [List.reverse_cons]; exact append_singleton _ _ ih
  simpa using f p.reverse

theorem clearStack (p : Word) (d : Nat) (r : Word)
    (h : (scan p (d+1)).1 < 6) :
    Reaches (pop (stack p d) r) (go (stack p (d+1)) r) := by
  induction p using snocInd generalizing d r with
  | nil =>
    simp [scan] at h
    exact pulse d r (by omega)
  | append_singleton p x ih =>
    rw [snoc,snoc]
    simp only [scan_split,scan] at h
    by_cases h2 : x = 2
    · subst x
      exact through2 r (ih (d+1) (3::r) h)
    by_cases h1 : x = 1
    · subst x
      cases d with
      | zero => exact ⟨1,rfl⟩
      | succ d => exact through2 r (ih d (3::r) h)
    simp [h1,h2] at h ⊢
    exact through2 r (ih d (3::r) h)

theorem process (p : Word) (r : Word) (v : Valid p) (h : debt p < 6) :
    Reaches (go [1] (p++r)) (go (stack p 0) r) := by
  induction p using snocInd generalizing r with
  | nil => exact ⟨0,rfl⟩
  | append_singleton p x ih =>
    have hv : Valid p := fun a ha => v a (by simp [ha])
    have hd : debt p < 6 := by
      unfold debt at *
      rw [scan_split] at h
      have mono : ∀ (w : Word) (d e : Nat), d ≤ e → (scan w d).1 ≤ (scan w e).1 := by
        intro w
        induction w with
        | nil => exact fun _ _ he => he
        | cons a w ind =>
          intro d e le
          have z := ind d e le
          simp only [scan]
          split <;> (try split) <;> omega
      exact Nat.lt_of_le_of_lt (mono p 0 _ (Nat.zero_le _)) h
    rw [List.append_assoc, List.singleton_append, snoc]
    apply (ih (x::r) hv hd).trans
    rcases v x (by simp) with rfl|rfl|rfl
    · exact ⟨1,rfl⟩
    · have h' : (scan p 1).1 < 6 := by simpa [debt,scan_split,scan] using h
      have hit : Reaches (go (stack p 0) (2::r)) (pop (stack p 0) (3::r)) := ⟨1,rfl⟩
      exact hit.trans ((clearStack p 0 (3::r) h').trans ⟨1,rfl⟩)
    · exact ⟨1,rfl⟩

theorem paint_join (bs : List Bool) (x y v : Bool) :
    paint v (bs ++ [x,y]) = paint v (bs ++ [x]) ++ [cmp x y] := by
  induction bs generalizing v with
  | nil => rfl
  | cons a bs ih => simp only [List.cons_append,paint,ih]

theorem unwind (bs : List Bool) (g : Nat) (x : Bool) (r : Word) (h : g < 6) :
    Reaches (back (marks bs (sentinel g)) (token x::r))
      (start (headWord g ++ paint (decide (g<2)) (bs++[x]) ++ r)) := by
  induction bs using snocInd generalizing x r with
  | nil => simpa [marks,paint,cmp] using finish g x r h
  | append_singleton bs b ih =>
    rw [List.append_assoc bs, List.singleton_append, paint_join]
    have first :
        Reaches (back (marks (bs++[b]) (sentinel g)) (token x::r))
          (back (marks bs (sentinel g)) (token b::cmp b x::r)) := by
      simp only [marks,List.foldl_append,List.foldl_cons,List.foldl_nil]
      cases b <;> cases x <;> first | exact ⟨1,rfl⟩ | exact ⟨3,rfl⟩
    apply first.trans
    simpa only [List.append_assoc,List.singleton_append] using ih b (cmp b x::r)

theorem oneEpoch (p : Word) (v : Valid (p++[2])) (h : debt (p++[2]) < 6) :
    Reaches (tick (start (p++[2]))) (start (sweep (p++[2]))) := by
  have a := process (p++[2]) [] v h
  rw [List.append_nil] at a
  change Reaches (go [1] (p++[2])) _
  apply a.trans
  rw [snoc]
  have first : Reaches (go (2 :: stack p 1) []) (back (stack p 1) [3,2]) := ⟨6,rfl⟩
  apply first.trans
  have bound : (scan p 1).1 < 6 := by simpa [debt,scan_split,scan] using h
  simpa only [sweep,out,scan_split,scan] using
    unwind (scan p 1).2 (scan p 1).1 false [2] bound

theorem validPaint (bs : List Bool) (x : Bool) : Valid (paint x bs) := by
  induction bs generalizing x with
  | nil => simp [Valid,paint]
  | cons y ys ih =>
    intro a ha
    rw [paint,List.mem_cons] at ha
    rcases ha with rfl|ha
    · split <;> (try split) <;> simp
    · exact ih y a ha

theorem validSweep (w : Word) : Valid (sweep w) := by
  have hd : ∀ g, Valid (headWord g) := by
    intro g
    unfold headWord
    split <;> simp [Valid] <;> grind
  intro a ha
  simp only [sweep,out,List.mem_append,List.mem_singleton] at ha
  rcases ha with (ha|ha)|rfl
  · exact hd _ a ha
  · exact validPaint _ _ a ha
  · simp

theorem shape (n : Nat) :
    Valid (epoch (n+1)) ∧ ∃ p, epoch (n+1) = p ++ [2] := by
  cases n with
  | zero => exact ⟨by simp [epoch,Valid],[],rfl⟩
  | succ k => exact ⟨validSweep _,out (epoch (k+1)) 0,rfl⟩

theorem advance (n : Nat) (h : debt (epoch n) < 6) :
    Reaches (tick (start (epoch n))) (start (epoch (n+1))) := by
  cases n with
  | zero => exact ⟨2,rfl⟩
  | succ k =>
    obtain ⟨v,p,e⟩ := shape k
    change Reaches (tick (start (epoch (k+1)))) (start (sweep (epoch (k+1))))
    rw [e] at v h ⊢
    exact oneEpoch p v h

def blank : Cfg := start []
def Halted (c : Cfg) : Prop := c.q = B ∧ c.x = 4

theorem progress (n : Nat) (hist : Through n) :
    ∃ t, n ≤ t ∧ run t blank = start (epoch n) := by
  induction n with
  | zero => exact ⟨0,Nat.le_refl _,rfl⟩
  | succ k ih =>
    have prev : Through k := fun j hj le => hist j hj (by omega)
    obtain ⟨t,ht,eq⟩ := ih prev
    obtain ⟨m,hm⟩ := advance k (safe k prev)
    exact ⟨t+(m+1),by omega,by rw [add,eq,run,hm]⟩

theorem absorbing {c : Cfg} (h : Halted c) (k : Nat) : run k c = c := by
  have a : tick c = c := by
    rcases c with ⟨q,l,x,r⟩
    change q = B ∧ x = 4 at h
    obtain ⟨rfl,rfl⟩ := h
    rfl
  induction k with
  | zero => rfl
  | succ k ih => rw [run,a,ih]

theorem safeSteps (k : Nat) (hist : Through k) : ¬ Halted (run k blank) := by
  intro h
  obtain ⟨t,ht,e⟩ := progress k hist
  have eq : run t blank = run k blank := by
    rw [← Nat.add_sub_of_le ht,add,absorbing h]
  rw [← eq,e] at h
  exact Control.noConfusion h.1

theorem halt_requires_breach (k : Nat) (h : Halted (run k blank)) :
    ∃ j, 205 ≤ j ∧ j ≤ k ∧ ceiling (j%89) < debt ((epoch j).drop 33) := by
  apply Classical.byContradiction
  intro hn
  apply safeSteps k _ h
  intro j hj le
  exact Nat.le_of_not_gt (fun e => hn ⟨j,hj,le,e⟩)

theorem nonhalting (h : Always) (k : Nat) : ¬ Halted (run k blank) :=
  safeSteps k (fun j hj _ => h j hj)

theorem original_nonhalting (h : OriginalGate) (k : Nat) : ¬ Halted (run k blank) :=
  nonhalting (relax h) k

/-- The first breach is at a *reached* epoch, strictly before B4. -/
theorem first_obstruction (k : Nat) (h : Halted (run k blank)) :
    ∃ j t, 205 ≤ j ∧ j ≤ t ∧ t < k ∧ run t blank = start (epoch j) ∧
      Through (j-1) ∧ stateAt j ∈ states ∧
      ceiling (j%89) < debt ((epoch j).drop 33) := by
  have first (n : Nat) : Through n ∨
      ∃ j, 205 ≤ j ∧ j ≤ n ∧ Through (j-1) ∧ ¬ Gate j := by
    induction n with
    | zero => left; intro j a b; omega
    | succ n ih =>
      rcases ih with ok | ⟨j,a,b,c,d⟩
      · by_cases z : Through (n+1)
        · exact Or.inl z
        have a : 205 ≤ n+1 := by
          apply Nat.le_of_not_gt; intro l
          apply z; intro j ge le; omega
        right
        refine ⟨n+1,a,by omega,ok,?_⟩
        intro late
        apply z
        intro j ge le
        by_cases e : j = n+1
        · exact e.symm ▸ late
        · exact ok j ge (by omega)
      · exact Or.inr ⟨j,a,by omega,c,d⟩
  obtain ⟨j,hj,_,prev,breach⟩ := (first k).resolve_left (fun f => safeSteps k f h)
  cases j with
  | zero => omega
  | succ n =>
    change Through n at prev
    obtain ⟨t,ht,eq⟩ := progress n prev
    obtain ⟨m,hm⟩ := advance n (safe n prev)
    have a : run (t+(m+1)) blank = start (epoch (n+1)) := by rw [add,eq,run,hm]
    have b : t+(m+1) < k := by
      apply Nat.lt_of_not_ge
      intro le
      have bad : run (t+(m+1)) blank = run k blank := by
        rw [← Nat.add_sub_of_le le,add,absorbing h]
      rw [← bad,a] at h
      exact Control.noConfusion h.1
    refine ⟨n+1,t+(m+1),hj,by omega,b,a,prev,?_,Nat.lt_of_not_ge breach⟩
    by_cases c : n+1 = 205
    · rw [c]; exact initOK
    have ge : 205 ≤ n := by omega
    exact (single n ge (reached n ge prev) (prev n ge (Nat.le_refl n))).1

#print axioms first_obstruction
#print axioms oneEpoch
#print axioms halt_requires_breach
#print axioms nonhalting
#print axioms original_nonhalting
end Raw
end Tape
