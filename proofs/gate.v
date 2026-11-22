(* gate.v — Formal proof of the fail-closed gate property for CORETEX.
   Compile with: coqc proofs/gate.v *)

Require Import Coq.extraction.ExtrOcamlBasic.

(* Types *)
Definition verdict := nat.
Definition verified := bool.

(* gate_serve: fail-closed gate.
   Returns None if not verified (kernel/spec vote mismatch),
   returns Some v if verified. *)
Definition gate_serve (ok : verified) (v : verdict) : option verdict :=
  if ok then Some v else None.

(* Theorem 1: when verification fails, gate_serve always returns None. *)
Theorem fail_closed : forall v : verdict,
  gate_serve false v = None.
Proof.
  intro v.
  unfold gate_serve.
  reflexivity.
Qed.

(* Theorem 2: a None-returning gate cannot produce a verdict.
   If gate_serve false v = Some r then we have a contradiction. *)
Theorem serve_requires_verification : forall (v : verdict) (r : verdict),
  gate_serve false v = Some r -> False.
Proof.
  intros v r H.
  unfold gate_serve in H.
  discriminate H.
Qed.

(* Corollary: verified = true is the only path to a verdict. *)
Theorem verified_necessary : forall (ok : verified) (v r : verdict),
  gate_serve ok v = Some r -> ok = true.
Proof.
  intros ok v r H.
  destruct ok.
  - reflexivity.
  - unfold gate_serve in H. discriminate H.
Qed.

(* Extract gate_serve to OCaml *)
Extraction "proofs/gate.ml" gate_serve.
