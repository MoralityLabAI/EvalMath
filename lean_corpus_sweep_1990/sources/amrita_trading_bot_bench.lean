/- UGCS-ENV-1082 amrita/trading-bot-bench: empty0 error0; return_reward clamp((tr+0.5)/1) bp; sharpe clamp((sr+1)/3) bp; drawdown_penalty max0 1-2md bp;
   reward .45*ret+.45*sharpe+.10*dd; num_trades0 zero; final clamp [0,1] exception0 bool. Basis points x10000 Int bp inputs. -/
def clamp01 (x : Int) : Int := if x<0 then 0 else if x>10000 then 10000 else x
def ret_bp (trbp : Int) : Int := clamp01 (trbp + 5000)
example : ret_bp 5000 = 10000 := by decide
example : ret_bp (-5000) = 0 := by decide
def sharpe_bp (srbp : Int) : Int := clamp01 ((srbp + 10000) / 3)
example : sharpe_bp 20000 = 10000 := by decide
example : sharpe_bp (-10000) = 0 := by decide
def dd_bp (mdbp : Int) : Int := let s := 10000 - 2*mdbp; if s<0 then 0 else s
example : dd_bp 0 = 10000 := by decide
example : dd_bp 6000 = 0 := by decide
def reward_bp (tr sr md : Int) (numTrades : Int) (err empty : Bool) : Int :=
 if empty || err then 0 else if numTrades==0 then 0 else
 let r := (4500*ret_bp tr)/10000 + (4500*sharpe_bp sr)/10000 + (1000*dd_bp md)/10000;
 clamp01 r
example : reward_bp 5000 20000 0 5 false false = 10000 := by decide
example : reward_bp (-5000) (-10000) 6000 0 false false = 0 := by decide
example : reward_bp 0 0 0 3 false false = 4749 := by decide
