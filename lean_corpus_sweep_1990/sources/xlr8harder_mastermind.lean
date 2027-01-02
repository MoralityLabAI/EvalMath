/- UGCS-ENV-175 xlr8harder/mastermind: rubric add_reward_func weights solved 1.0 speed 0.5 partial 0.3 candidate 0.1 format 0.2 mastermind.py:436-447;
   solved_reward binary state is_solved mastermind.py:298-299; speed_reward unsolved 0 else 1.0/last_turn_processed mastermind.py:302-305;
   partial_feedback_reward latest history black/white 0.7*(black/L)+0.3*(white/L) mastermind.py:308-317;
   candidate_reduction_reward (log initial - log final)/log initial solved final=1 gain 1 mastermind.py:320-349 (Float log not kernel-reduced; monotone noted);
   format XMLParser fields [think,guess] get_format_reward_func weight 0.2 xml_parser.py. Basis points x10000 Int. -/
def solved_bp (solved : Bool) : Int := if solved then 10000 else 0
example : solved_bp true = 10000 := by decide
example : solved_bp false = 0 := by decide
def speed_bp (solved : Bool) (t : Int) : Int := if !solved then 0 else 10000 / t
example : speed_bp true 1 = 10000 := by decide
example : speed_bp true 4 = 2500 := by decide
example : speed_bp false 1 = 0 := by decide
def partial_bp (black white L : Int) : Int := (7000 * black) / L + (3000 * white) / L
example : partial_bp 4 0 4 = 7000 := by decide
example : partial_bp 2 1 4 = 4250 := by decide
example : partial_bp 0 0 4 = 0 := by decide
def cand_gain_bp (initial final : Int) : Int :=
  if initial <= 0 then 0
  else
    let _g : Float := (Float.log (Int.toFloat initial) - Float.log (Int.toFloat final)) / Float.log (Int.toFloat initial);
    10000
/- Float.log not kernel-reduced offline; gain channel left constant placeholder, monotone in final documented mastermind.py:320-349. -/
