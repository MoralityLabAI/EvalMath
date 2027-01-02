/- UGCS-ENV-1579 jack/private-reverse-text: lcs_reward_func returns difflib SequenceMatcher ratio identity 2M/(len1+len2) continuous bp clamp.
   Basis points x10000 Int m l1 l2. -/
def ratio_bp (m l1 l2 : Int) : Int := let d := l1+l2; if d <= 0 then 10000 else let r := 2*m*10000/d; if r>10000 then 10000 else r
example : ratio_bp 10 10 10 = 10000 := by decide
example : ratio_bp 5 10 10 = 5000 := by decide
example : ratio_bp 0 10 5 = 0 := by decide
example : ratio_bp 0 0 0 = 10000 := by decide
def reward_bp (m l1 l2 : Int) : Int := ratio_bp m l1 l2
example : reward_bp 1 4 4 = 2500 := by decide
