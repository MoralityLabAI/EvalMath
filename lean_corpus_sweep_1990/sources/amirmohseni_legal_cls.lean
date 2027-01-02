/- UGCS-ENV-181 amirmohseni/legal-cls: reward_cls weighted sum legal_w default1 * reward_legal + topic_w default1 * reward_topic (legal_cls.py reward_cls);
   default allow_dont_know False => all wrong_penalty(-2.0) paths collapse 0.0; reward_legal binary pred==expected 1 else0; reward_topic default binary top==gold_topic 1 else0 (not-in-LEGAL_TOPICS 0);
   rubric weights reward_cls 1.0 others diagnostic weight0. Basis points x10000 Int bools. -/
def legal_bp (correct : Bool) : Int := if correct then 10000 else 0
example : legal_bp true = 10000 := by decide
example : legal_bp false = 0 := by decide
def topic_bp (exact : Bool) : Int := if exact then 10000 else 0
example : topic_bp true = 10000 := by decide
def reward_cls_bp (lw tw l t : Int) : Int := (lw * l) / 10000 + (tw * t) / 10000
example : reward_cls_bp 10000 10000 10000 10000 = 20000 := by decide
example : reward_cls_bp 10000 0 10000 10000 = 10000 := by decide
