/- UGCS-ENV-97 0xcsauron/my-env: degenerate constant verifier reward = 1.0 for any (output,task) (my_env.py verify return 1.0).
   Basis points x10000; constant channel, no weights. -/
def verify_bp (out task : Unit) : Int := 10000
example : verify_bp () () = 10000 := by decide
example : verify_bp () () = verify_bp () () := by decide
