import Lean.Elab.Frontend

/- Reuse only the expensive import. Each file starts from the same immutable
   Mathlib environment, with no declarations from preceding runs. -/
open Lean Elab

def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  let opts := ({} : Options).setBool `autoImplicit false
  let ctx := Parser.mkInputContext "import Mathlib\n" "Header.lean"
  let (header, _, messages) ← Parser.parseHeader ctx
  unsafe enableInitializersExecution
  let (base, log) ← processHeader header opts messages ctx
    (mainModule := `OAI.Computability.UniqueGames.Model)
  for msg in log.toList do IO.println (← msg.toString)
  if log.hasErrors then throw <| IO.userError "Mathlib import failed"
  for file in args do
    let input := Parser.mkInputContext (← IO.FS.readFile file) file
    let (h, parser, msgs) ← Parser.parseHeader input
    if msgs.hasErrors || HeaderSyntax.isModule h || HeaderSyntax.imports h != HeaderSyntax.imports header then
      throw <| IO.userError s!"unexpected header in {file}"
    IO.println s!"BEGIN {file}"
    let state ← IO.processCommands input parser (Command.mkState base msgs opts)
    for msg in state.commandState.messages.toList do IO.println (← msg.toString)
    let failed := state.commandState.messages.hasErrors
    IO.println s!"END {file} {if failed then "error" else "ok"}"
    (← IO.getStdout).flush
