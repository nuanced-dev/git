# Development checks

These are diagnostics from the pinned Rattle theorem step while the full
standard library was building. The scratch copy used the corresponding
`core::` names for `std::` imports and linked only core contracts. These
checks provide feedback during development. The release gate uses the
unmodified package, all dependencies, typing, and the executable verdict.

1. [Imports](attempt-1.log) must precede the declarations.
2. [Base cases](attempt-2.log) need a typed equality. Use `true ≡ true`.
3. [First proof obligations](attempt-3.log) concern the raw name comparison
   and reconstruction of the wire record. The automatic tactic discharges
   the suffix recursion, profile, size, and serialization obligations.
4. [Tactic syntax](attempt-4.log) requires one list of lemmas.
5. [Missing length relation](attempt-5.log) remains after supplying the
   slice equality and two take/append/drop identities. Adding `lengths`
   proves that the reconstructed width is the original byte.

The next scratch theorem had SHA-256
`0fd7766f1fbbde57e1d68829d7788523c4eaef85ac47f0c837e833dcc685e6b0`.
[Removing the name check](negative.log) reopened the comparison proof.
See the parent directory for the actual executable gate.
