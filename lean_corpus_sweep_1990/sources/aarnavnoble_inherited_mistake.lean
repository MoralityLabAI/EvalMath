/- UGCS-ENV-194 aarnavnoble/inherited-mistake: episode reward float(trace.state.db == self.data.goal) exact dict equality final shop db vs goal binary 1/0 weight1.0.
   Basis points x10000 Int bool dbEq. -/
def db_bp (dbEq : Bool) : Int := if dbEq then 10000 else 0
example : db_bp true = 10000 := by decide
example : db_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := db_bp b
example : reward_bp false = 0 := by decide
