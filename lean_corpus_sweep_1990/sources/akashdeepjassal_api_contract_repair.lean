/- UGCS-ENV-200 akashdeepjassal/api-contract-repair: reward float(result.exit_code==0) binary per episode weight default1; held-out tests separate.
   Basis points x10000 Int bool exit0. -/
def api_bp (exit0 : Bool) : Int := if exit0 then 10000 else 0
example : api_bp true = 10000 := by decide
example : api_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := api_bp b
example : reward_bp false = 0 := by decide
