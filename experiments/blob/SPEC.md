# B1 · SHA-1 blob, stdin only

For any finite byte sequence b with n = |b| ≤ 9999, let d be the shortest
nonempty base-ten numeral for n, most significant digit first (zero is “0”).
Each position k from the right is byte 48 + (floor(n / 10^k) mod 10).
Define S(b) = [98,108,111,98,32] ++ d ++ [0] ++ b.
For any pure hash H the object value is H(S(b)). Display SHA-1 as 40 lowercase
hex digits and LF with status zero. No object storage, filters or repository
configuration. Reject larger inputs in the adapter. Four digits exercise
multiple carries while allowing exhaustive length tests and a finite proof.

Implementer owns a total Rattle serializer over valid immutable input and
exclusive storage with adequate capacity, and the proof of exact returned
bytes and hash congruence. Assume sufficient resources and the pinned Rattle
trusted base including compiler, models and library contracts. Trust library
SHA-1. IO, adapters, allocation, Git C and compatibility beyond this domain
remain outside the proof.

Reviewer owns independent byte and process comparisons, compiled upstream
t1007 and a same-length corruption rejected by proof and exposed at runtime.
Require both gates before considering integration. Commit evidence and
remaining risks for a fresh reviewer.

## Follow-on assignments after B1

These are design references. No external project supplies our oracle or
a proof dependency. Keep the pinned Git executable and independent byte
checks. Record which claims apply to the model, the Rattle implementation
and the tested adapter separately.

- B2 implementer. Adapt [Mochi's two laws](https://github.com/BasisResearch/mochi/blob/cec93b2746967704132a5a3589db1b77b2972c9c/spec/Mochi/Git/Codec.lean)
  to B1's narrower blob domain. For every supported b, D(S(b)) = Some(b).
  Whenever D(x) = Some(b), require |b| ≤ 9999 and S(b) = x byte for byte.
  Reject leading zeroes, wrong type or size, missing delimiters, truncation
  and extra bytes. NUL inside the payload is ordinary data. In the spirit of
  [rgit](https://github.com/huntharo/rgit/blob/3689ad07ed34664a63bb5c93a1bbac5f638300a7/formal/spec/RgitSpec/Object.lean),
  recover the payload from the frame and derive injectivity before hashing.
  Equality of IDs never implies equality of payloads here. Git hash-object
  frames raw input, so it cannot serve as a malformed-frame parser oracle.
- Tree implementer. Use raw 20-byte SHA-1 IDs. Following
  [Silmaril](https://github.com/hiloopai/silmaril-lean/blob/2e77a70237337983ad2d84a2501c466d633661a0/Silmaril/Formats/Git/Native/Defs.lean),
  separate unique names from directory-sensitive order. Compare byte names
  with virtual slash for directories and NUL for other entries. For example,
  file a.c sorts before directory a, which sorts before file a0. Reject
  duplicate raw names even when modes differ. Check against pinned Git.
- Commit implementer. State the supported field profile and preserve parent
  order and exact message bytes. Report exclusions explicitly.

Reviewer must distinguish canonical byte recovery from semantic Git validity.
Neither inverse law establishes fsck acceptance, referenced object existence,
valid parent relationships, storage correctness or graph properties.
