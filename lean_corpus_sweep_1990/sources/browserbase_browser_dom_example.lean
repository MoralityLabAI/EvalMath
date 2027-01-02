/- UGCS-ENV-245 browserbase_browser_dom_example: ## Score definition exact arithmetic  Episode reward = judge_answer * 1.0 (single reward func, weight 1.0, browser_dom_example.py L128). judge_answer  (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
