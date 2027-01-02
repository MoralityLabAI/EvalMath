/- UGCS-ENV-1230 apullin/chess-env: per-step penalties no move -0.1 format illegal -0.2 legal baseline0; gameover 1-0 mover white1 else-1; 0-1 inverse; draw0; cumulative sum staged Int bp branches cited kernel slow examples omitted. -/
def step_bp (noMove illegal legal : Bool) (moverWhite : Bool) : Int :=
 if noMove then -1000 else if illegal then -2000 else if legal then 0 else 0
def gameover_bp (whiteWins : Bool) (moverWhite : Bool) : Int :=
 if whiteWins then (if moverWhite then 10000 else -10000)
 else (if moverWhite then -10000 else 10000)
def draw_bp : Int := 0
