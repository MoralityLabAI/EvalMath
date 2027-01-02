/- UGCS-ENV-41 rayy/doc-generator: rubric weights [1.0,1.0,0.8,1.0,1.2,0.8] UNNORMALIZED sum 5.8 (source doc_generator/__init__.py line 376).
   Basis points x10000 => episode max 58000. has_returns tiers 1.0/0.5/0.0 line 296; completeness six-bool mean line 335. -/
def returns_bp (hasRet hasType : Bool) : Int := if hasRet && hasType then 10000 else if hasRet then 5000 else 0
example : returns_bp true true = 10000 := by decide
example : returns_bp true false = 5000 := by decide
example : returns_bp false false = 0 := by decide
def compl_bp (bools : Int) : Int := bools * 10000 / 6
example : compl_bp 6 = 10000 := by decide
example : compl_bp 3 = 5000 := by decide
example : (10000 + 10000 + 8000 + 10000 + 12000 + 8000 : Int) = 58000 := by decide
