/- UGCS-ENV-184 bitdrongo/geopolitical-claim-verification: GeoClaimRubric weights verdict_match0.4 source_weighting0.3 caveat_quality0.2 hallucination_check0.1 sum1.0;
   verdict_match binary exact upper label match empty either side0; source_weighting gold UNVERIFIED deterministic 1 if not cited else0 otherwise LLM judge opaque;
   caveat_quality LLM judge opaque; hallucination_check deterministic source-id existence bool. Composite weighted sum bp. -/
def comp_bp (v s c h : Int) : Int := (4000 * v) / 10000 + (3000 * s) / 10000 + (2000 * c) / 10000 + (1000 * h) / 10000
example : comp_bp 10000 10000 10000 10000 = 10000 := by decide
example : comp_bp 10000 0 0 0 = 4000 := by decide
example : comp_bp 0 10000 0 0 = 3000 := by decide
def verdict_bp (eq : Bool) : Int := if eq then 10000 else 0
example : verdict_bp true = 10000 := by decide
def unsrc_bp (cited : Bool) : Int := if cited then 0 else 10000
example : unsrc_bp false = 10000 := by decide
