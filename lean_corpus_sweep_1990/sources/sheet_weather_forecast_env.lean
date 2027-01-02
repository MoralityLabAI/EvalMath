/- UGCS-ENV-48 sheet/weather-forecast-env: rubric weights [0.4,0.35,0.25] (source weather_forecast_env/__init__.py line 201).
   Basis points x10000; accuracy component caps lines 113,118,122-130; completeness word-overlap frac line 160; terminology found/5 cap line 188. -/
def frac_bp (a b : Int) : Int := if b > 0 then a * 10000 / b else 0
example : frac_bp 3 4 = 7500 := by decide
def terms_bp (found : Int) : Int :=
  let r := found * 2000;
  if r > 10000 then 10000 else r
example : terms_bp 5 = 10000 := by decide
example : terms_bp 2 = 4000 := by decide
example : (4000 + 3500 + 2500 : Int) = 10000 := by decide
