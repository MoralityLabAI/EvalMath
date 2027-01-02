/- UGCS-ENV-182 andrewmead/pydantic-adherence: pydantic_adherence_reward_func = parser.get_format_reward_func()(completion, verification_info) weight sole;
   validate_completion returns error None ->1.0 else0.0 binary; config exec/model_rebuild external. Basis points x10000 Int bool. -/
def valid_bp (errNone : Bool) : Int := if errNone then 10000 else 0
example : valid_bp true = 10000 := by decide
example : valid_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := valid_bp b
example : reward_bp false = 0 := by decide
