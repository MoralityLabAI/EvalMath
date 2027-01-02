/- UGCS-ENV-1260 basilaa/puzzle-solver: weights [format0.2 logic0.3 completeness0.2 sudoku0.3] component capped sums cited weighted sum exact Float staged kernel slow examples omitted. -/
def bas_float (fmt lg comp sud : Float) : Float := 0.2*fmt + 0.3*lg + 0.2*comp + 0.3*sud
