/- UGCS-ENV-1061 alaminai/biology-bioinformatics: biology_analysis_reward five tool-name substring bools each +0.2 return min(score,1.0); outcome grid fifths.
   Basis points x10000 Int five bools sum clamp. -/
def bio_bp (a b c d e : Bool) : Int :=
 let s := (if a then 2000 else 0)+(if b then 2000 else 0)+(if c then 2000 else 0)+(if d then 2000 else 0)+(if e then 2000 else 0);
 if s>10000 then 10000 else s
example : bio_bp true true true true true = 10000 := by decide
example : bio_bp true false false false false = 2000 := by decide
example : bio_bp false false false false false = 0 := by decide
example : bio_bp true true false false false = 4000 := by decide
def reward_bp (a b c d e:Bool) : Int := bio_bp a b c d e
example : reward_bp true true true false false = 6000 := by decide
