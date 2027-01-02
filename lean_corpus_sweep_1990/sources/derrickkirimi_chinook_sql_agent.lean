/- UGCS-ENV-1381 derrickkirimi/chinook-sql-agent: reward match*(1+bonus) match set equality bool; bonus scale0.1 half15/(15+calls) if calls>0 else0 efficiency gate; is_literal override0 staged Float kernel slow examples omitted. -/
def chinook_float (mbool : Bool) (calls : Float) (literal : Bool) : Float :=
 let m := if mbool && !literal then 1.0 else 0.0;
 let bonus := if calls <= 0.0 then 0.0 else 0.1*15.0/(15.0+calls);
 m * (1.0 + bonus)
