/- UGCS-ENV-2170 titsi_data_cleaning_pipeline: weights [0.30, 0.25, 0.25, 0.20] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
