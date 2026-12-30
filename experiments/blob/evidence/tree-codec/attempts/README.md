# Tree decoder development checks

These are failed development goals, retained in order. The fast check
used the pinned Rattle theorem command with core contracts, substituting
`core::` for `std::` in a disposable copy. Only the later standard library
build and verdict bind the executable.

- [a1](a1.log) and [a2](a2.log) exposed a missing second let and a reserved name.
- [a3](a3.log) needed the take/drop laws for a short slice.
- [a4](a4.log) needed equality of slices in the reverse direction to show
  the guard cannot reject distinct names. The next check passed.
- [a6](a6.log) fixed the layout of a multiline contract.
- [a7](a7.log) exposed the scratch prefix, round trip and injectivity goals.
  Applying the head recovery lemma through the list, then using a common
  slot bound for both lists, closed them.
- [a9](a9.log) exposed the obligations when composing the actual wire
  serializer and decoder. Instantiating recovery at the serializer's final
  entries and decoder's initial capacity closed the goals.
- The [old ordering mutation](ordering.log) removed a branch now named
  by the completeness proof. The final control keeps the branch and
  restricts its check to equal modes, isolating the raw-name failure.
