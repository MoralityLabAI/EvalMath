# EVAL-CI-02 Lean build repair

Original source: e537de7b216561e590263a873c98bd7a19755c6f.
[Failed hosted build, job 146384131165](https://github.com/MoralityLabAI/EvalMath/actions/runs/47744801078/job/146384131165).

The compiler reported four errors: two terminalChoice simplification branches
lost the negated min inequality when it was rewritten; one sequential_lower
addition lemma used the opposite argument order in the pinned Lean version;
one sequential_attains branch expanded the acquisition cost before applying
the branch hypothesis. The patch uses explicit specialized inequalities,
componentwise addition monotonicity, and resolves the conditional before
unfolding its cost. No theorem statement changes. The failed original run
is part of the evidence history. New kernel and axiom checks are pending.
