/- UGCS-ENV-349 sshell_poker_winner: ## Score definition exact arithmetic accuracy(completion, answer): flatten messages to text, extract_player_number(text) == int(answer) -> 1.0 else 0. (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
