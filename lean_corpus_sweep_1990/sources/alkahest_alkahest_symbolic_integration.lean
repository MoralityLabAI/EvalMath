/- UGCS-ENV-65 alkahest/alkahest-symbolic-integration: verify tiers 1.0 exact/constant/egraph-zero, 0.9 all-8 spot checks, 0.0 otherwise;
   declined non-elementary -> 1.0, elementary declined -> -0.2, wrong attempt non-elementary reward<=0 -> -0.5. Basis points x10000 allow negatives. -/
def tier_bp (exact const eg zero8 : Bool) (declined elem : Bool) : Int :=
  if declined && !elem then 10000
  else if declined && elem then -2000
  else if exact || const || eg then 10000
  else if zero8 then 9000
  else if !elem then -5000
  else 0
example : tier_bp true false false false false false = 10000 := by decide
example : tier_bp false false false true false false = 9000 := by decide
example : tier_bp false false false false true true = -2000 := by decide
example : tier_bp false false false false true false = 10000 := by decide
