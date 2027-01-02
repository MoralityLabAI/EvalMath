/- UGCS-ENV-191 egebartu/turkish-qa: correct_answer response last content strip().lower(); expected answer strip().lower();
   return1.0 if expected in response else0.0 substring containment binary. Basis points x10000 Int bool contains. -/
def qa_bp (contains : Bool) : Int := if contains then 10000 else 0
example : qa_bp true = 10000 := by decide
example : qa_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := qa_bp b
example : reward_bp true = 10000 := by decide
