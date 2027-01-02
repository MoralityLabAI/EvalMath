/- UGCS-ENV-21 alexnguyen/time-series-forecasting: rubric weights [0.5,0.3,0.2] (source __init__.py line 340).
   Basis points x10000. forecast_accuracy score=exp(-2*mape) clamped round4 line 209-210 (Float.exp kernel-reduction not attempted);
   pattern_detection score/total with total always 4.0 lines 226,267-269. -/
def pattern_bp (trend dirn period noise : Int) : Int := (trend + dirn + period + noise) / 4
example : pattern_bp 10000 10000 10000 10000 = 10000 := by decide
example : pattern_bp 10000 10000 5000 10000 = 8750 := by decide
example : pattern_bp 0 0 0 0 = 0 := by decide
example : (5000 + 3000 + 2000 : Int) = 10000 := by decide
def expl_bp (sec len concepts data method : Int) : Int :=
  let s := sec + len + concepts + data + method;
  if s > 10000 then 10000 else s
example : expl_bp 2000 2000 3000 1500 1500 = 10000 := by decide
