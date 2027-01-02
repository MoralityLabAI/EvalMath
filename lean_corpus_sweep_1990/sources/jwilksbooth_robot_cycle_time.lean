/- UGCS-ENV-1649 jwilksbooth/robot-cycle-time: jwilksbooth/robot-cycle-time: Total=0.10*format bool +0.40*feasibility bool +0.50*exp(-5*(T-T*)/T*) T>=T* feasible T==T* exp0=1 optimal total1.0 Float formula staged kernel reduction slow offline examples omitted. -/
def total_float (fmt feas : Bool) (T Tstar : Float) : Float :=
 let e := Float.exp (-5.0*(T-Tstar)/Tstar);
 (if fmt then 0.10 else 0.0) + (if feas then 0.40 else 0.0) + 0.50*e
