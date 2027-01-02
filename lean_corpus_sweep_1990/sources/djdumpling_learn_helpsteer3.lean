/- UGCS-ENV-188 djdumpling/learn-helpsteer3: preferred_side_accuracy default variant =1.0 if parsed <answer> strip().upper() == answer.strip().upper() else0.0 binary A/B;
   add_reward_func default weight1.0 rubric.py:68-70; advantage variant subtracts baseline opaque; metrics add_metric weight0.
   Basis points x10000 Int bool eqUpper. -/
def side_bp (eqUpper : Bool) : Int := if eqUpper then 10000 else 0
example : side_bp true = 10000 := by decide
example : side_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := side_bp b
example : reward_bp true = 10000 := by decide
