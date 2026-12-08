/-!
# Basic structure of an Act

A section is its number, heading, chapter and its provisions in order. Each provision
keeps its path, its kind and its exact text. A path is a list of labels such as
`["2", "b", "i"]` for sub-section (2), clause (b), sub-clause (i), or `["1", "proviso2"]`
for the second proviso to sub-section (1).

A cross-reference resolves when its target path is a prefix of some provision path in
the target section. Generated files state one theorem per reference, so the Lean kernel
checks every reference the parser found.

A punishment rule is one "shall be punished with ..." clause turned into typed fields,
next to the exact clause text. Terms are in months. Severity puts every punishment on
one scale: a term in months, then life, then life for the remainder of natural life,
then death.
-/

namespace IndiaCode

structure Prov where
  path : List String
  kind : String
  text : String
  deriving Repr

structure Sec where
  num : String
  heading : String
  chapter : String
  provs : List Prov
  deriving Repr

/-- `p` is a prefix of `q`. -/
def isPrefix : List String → List String → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && isPrefix as bs

/-- The target path (labels below the section number) exists in the section.
The empty path is the section itself. -/
def Sec.has (s : Sec) (p : List String) : Bool :=
  p.isEmpty || s.provs.any (fun q => isPrefix p q.path)

inductive Fine where
  | none | optional | mandatory
  deriving Repr, DecidableEq

structure Rule where
  section_ : String
  path : List String
  text : String
  death : Bool
  life : Bool
  lifeNatural : Bool
  imprisonment : String
  minMonths : Option Nat
  maxMonths : Option Nat
  fine : Fine
  fineMin : Option Nat
  fineMax : Option Nat
  /-- The term "may extend to imprisonment for life". -/
  termToLife : Bool
  communityService : Bool
  /-- The clause points to another punishment ("in the same manner as ...") instead of stating one. -/
  relative : Bool
  /-- The clause offers a fine on its own as an alternative ("or with fine"). -/
  fineAlone : Bool
  deriving Repr

def Rule.severity (r : Rule) : Nat :=
  if r.death then 100002
  else if r.lifeNatural then 100001
  else if r.life then 100000
  else r.maxMonths.getD 0

/-- A stated minimum term is no longer than the stated maximum term. -/
def Rule.minLeMax (r : Rule) : Bool :=
  match r.minMonths, r.maxMonths with
  | some m, some x => decide (m ≤ x)
  | _, _ => true

/-- A term with a stated minimum also has an upper limit, either a number of months or
imprisonment for life. Rules that only set a floor on another punishment are left out. -/
def Rule.termHasMax (r : Rule) : Bool :=
  r.relative || r.minMonths.isNone || r.maxMonths.isSome || r.termToLife

/-- The rule states its own punishment and allows a term above ten years with neither death
nor life, so it fits none of the grades in sections 249 and 259. -/
def Rule.inTierGap (r : Rule) : Bool :=
  !r.relative && !r.death && !r.life && !r.lifeNatural && decide (120 < r.maxMonths.getD 0)

/-- A minimum fine is no larger than a maximum fine. -/
def Rule.fineBounds (r : Rule) : Bool :=
  match r.fineMin, r.fineMax with
  | some a, some b => decide (a ≤ b)
  | _, _ => true

/-- A mandatory minimum term is not undercut by a fine-alone alternative. -/
def Rule.minimumBinds (r : Rule) : Bool :=
  r.minMonths.isNone || !r.fineAlone

/-- The highest severity among a list of rules (for a provision with several clauses). -/
def maxSeverity (rs : List Rule) : Nat :=
  rs.foldl (fun a r => max a r.severity) 0


/-! ## Structure checks computed from the stored provisions -/

/-- Labels of one kind directly under `parent`, in order of first appearance,
leaving out anything inside an Illustration. -/
def Sec.labels (s : Sec) (kind : String) (parent : List String) : List String :=
  ((s.provs.filter (fun p => p.kind == kind && p.path.dropLast == parent
      && !p.path.contains "illustration")).map (fun p => p.path.getLastD "")).eraseDups

def numberLabels (n : Nat) : List String := (List.range n).map (fun i => toString (i + 1))

def letterLabels (n : Nat) : List String :=
  (List.range n).map (fun i => (["a","b","c","d","e","f","g","h","i","j","k","l","m","n","o",
    "p","q","r","s","t","u","v","w","x","y","z"].getD i "?"))

def romanLabels (n : Nat) : List String :=
  (List.range n).map (fun i => (["i","ii","iii","iv","v","vi","vii","viii","ix","x","xi","xii",
    "xiii","xiv","xv","xvi"].getD i "?"))

/-- The labels of a kind under a parent run 1, 2, 3 ... or a, b, c ... or i, ii, iii ... with no gap. -/
def Sec.sequential (s : Sec) (kind : String) (parent : List String) : Bool :=
  let ls := s.labels kind parent
  if kind == "sub" then ls == numberLabels ls.length
  else if kind == "clause" then ls == letterLabels ls.length
  else ls == romanLabels ls.length

end IndiaCode
