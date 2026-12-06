/-!
# Basic structure of an Act

A section is its number, heading, chapter and the list of provision paths found in it.
A path is a list of labels such as `["2", "b", "i"]` for sub-section (2), clause (b),
sub-clause (i), or `["1", "proviso2"]` for the second proviso to sub-section (1).

A cross-reference resolves when its target path is a prefix of some provision path in
the target section. Generated files state one theorem per reference, so the Lean kernel
checks every reference the parser found.
-/

namespace IndiaCode

structure Sec where
  num : String
  heading : String
  chapter : String
  paths : List (List String)
  deriving Repr

/-- `p` is a prefix of `q`. -/
def isPrefix : List String → List String → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && isPrefix as bs

/-- The target path (labels below the section number) exists in the section.
The empty path is the section itself. -/
def Sec.has (s : Sec) (p : List String) : Bool :=
  p.isEmpty || s.paths.any (isPrefix p)

end IndiaCode
