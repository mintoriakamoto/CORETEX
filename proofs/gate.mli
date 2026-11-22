
type nat =
| O
| S of nat



type verdict = nat

type verified = bool

val gate_serve : verified -> verdict -> verdict option
