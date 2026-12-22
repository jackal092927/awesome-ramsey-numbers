[Awesome Ramsey Numbers](../README.md) · [Evidence guide](../CONTRIBUTING.md)

# This project's results

The maintainers' own results appear in the index with the same labels as everyone else's. None of them has been refereed or independently reviewed by a mathematician. A conditional result depends on statements that this project has not proved, and the chart never counts it as a record.

## A larger constant term in the diagonal lower bound · 22 December 2026

[Repository](https://github.com/jackal092927/diagonal-ramsey-lower-bound) · [Paper (PDF)](https://github.com/jackal092927/diagonal-ramsey-lower-bound/blob/main/paper/main.pdf) · Cheng Xin

For all sufficiently large $k$,

$$
R(k,k)>\frac{\sqrt2}{e}\,2^{k/2}\Bigl(k+\tfrac12\log k+\tfrac12\log(2\pi)-2+\log\tfrac{17}{40}\Bigr),
$$

and the liminf of $eR(k,k)/(\sqrt2\,2^{k/2})-k-\tfrac12\log k$ is at least $\tfrac12\log(2\pi)-2+\log\xi\approx-1.93293$, with $\xi\approx0.42662$. Gu's December preprint gives $\tfrac12\log(2\pi)-3\approx-2.08106$, so the additive constant rises by $1+\log\xi\approx0.148$. The base $\sqrt2$ and the coefficient of $\log k$ are unchanged. The argument builds on Gu's recolouring method. It adds a stopping rule that counts repeated random labels on tree links and replaces whole branches by single cliques.

The Lean library has 126 modules for Lean 4.29.1 and Mathlib. `Round2.diagonal_ramsey_fixed` and `Round2.diagonal_ramsey_liminf` are stated for the least $n$ such that every `SimpleGraph (Fin n)` has a $k$-clique or an independent $k$-set. All declarations depend only on `propext`, `Classical.choice` and `Quot.sound`, with no `native_decide`. The library was built from source and replayed twice by `leanchecker`.

## A diagonal upper bound below 2.981864 · 20 December 2026

[Repository](https://github.com/jackal092927/diagonal-ramsey-upper-bound) · [Paper (PDF)](https://github.com/jackal092927/diagonal-ramsey-upper-bound/blob/main/paper/main.pdf) · Cheng Xin. An arXiv version will follow.

The Lean declaration `Tuned.final_bound` states

$$
\limsup_{k\to\infty}R(k,k)^{1/k}\le e^{1.092548494432196}<2.9818636603802120 .
$$

The same declaration gives an $N$ such that $R(k,k)<2.9818636603802120^k$ for every $k\ge N$. It restates this for the least forcing order, as $r\cdot(10^{16})^k<29818636603802120^k$. Here $R(k,k)$ is the least $m$ for which every simple graph on `Fin m` has a $k$-clique or an independent $k$-set. The value of $N$ is not given.

### What changed

The proof keeps the pooled-price method and the price table of [Grenfell's third revision](https://hexagonmath.org/pdf/2612.04268v3). The new work is in the finite certificate, which Grenfell's descent theorem turns into a bound:

- The grid denominator rises from 51,200 to 979,200.
- The tangent to the entropy function stays at $1/100$, and the descent now starts at $1/102$. That start requires $102F(1/102)>101\log(100/99)+\log100$. The certificate checks this inequality, together with the slope at the junction and the cover of the interval.
- The early offers are chosen again. From grid point 173,875 a rectangle cover handles every degree.
- The certificate uses 1,470 offers from the unchanged table. An exact check expands it to 960,003 grid nodes and verifies 36,460,344 corner inequalities. The smallest normalized margin exceeds $2.90\times10^{-12}$.

Four certificates were checked on the same day. Each improves the one before it.

Certificate | Exponent $2F(1/2)$ | Strict base
--- | ---: | ---:
First target | 1.092568330696266 | 2.981923
Checkpoint | 1.092551531849816 | 2.981873
Finer grid | 1.092548920787114 | 2.9818649317127195
Earlier descent | 1.092548494432196 | 2.9818636603802120

### What was checked

- **Build from source.** On the project's server, Lean 4.35.0 compiled all 4,749 upstream modules of the Swarm Math RamseyLean project, the 46 modules of Grenfell's third revision and 18 new modules for each certificate.
- **No unproved hypotheses.** The final link discharges all three admissibility hypotheses with the upstream lemmas `Subthree.listed_price`, `FineSolo.admissible` and `Heat.Scalar.upgrade`. No `sorry` remains.
- **Axioms.** The axiom report for `Tuned.final_bound` lists `propext`, `Classical.choice`, `Quot.sound` and eight `native_decide` evaluations. Four of the evaluations come from the upstream projects and four from the new certificate. The proof therefore trusts the compiler for these finite computations, as Grenfell's revision does.
- **Replay.** `leanchecker` replayed the third revision, the new modules and the final theorem. The upstream modules, mathlib and the eight compiled evaluations were not replayed from an empty kernel.
- **Arithmetic.** Python scripts recheck the finite certificate on their own, with exact fractions. They do not prove admissibility or the step from the certificate to Ramsey numbers. The Lean proof covers those steps.

The Lean sources, the certificate, its checkers and the build logs are in [diagonal-ramsey-upper-bound](https://github.com/jackal092927/diagonal-ramsey-upper-bound). That repository stores no upstream file. Its build script fetches Swarm Math and Grenfell's revision 3 at the pinned commits and checks them against their own manifests. It then regenerates the thirteen modules that adapt Grenfell's, from his files and our certificate, and checks each against the digest of the source compiled in the first build. The declaration is pinned in [the Lean pins](../data/lean.json).

**Not claimed.** This is not a claim of priority or optimality. The certificate is not known to be optimal for the method.

**Upstream.** [Grenfell, revision 3](https://github.com/macklpgr/ramsey-pooled-prices/tree/7d6658d7ac5511deeae0b3347d764a5555c1f050/revision3) supplies the price table and the descent theorem. [Swarm Math RamseyLean](https://github.com/wamlat/swarm-math/tree/f1ae579423838533405f9c3c84d616667760427a/diagonal-ramsey-2.9921/RamseyLean) supplies the graph definitions and the underlying analysis. Both are pinned at the commits shown.

## Earlier results

These are in the companion repository [ramsey-bounds-reproducible](https://github.com/jackal092927/ramsey-bounds-reproducible), which has been public since 30 August 2026, and in an arXiv preprint.

- **Conditional diagonal upper bound, 30 August 2026.** $R(k,k)\le3.780685290^{k+o(k)}$, with a certified unrounded base below 3.780685288379640114. It depends on three interfaces from Yang and Mao, arXiv 2608.01962v1. A six-stage interval-arithmetic chain certifies the base. Later unconditional bounds are much smaller.
- **Conditional fixed-ratio lower bound, 30 August 2026.** In the Gaussian construction of Lin and Niu for $R(\ell,\lfloor C\ell\rfloor)$, a controlled boundary residual adds $\widehat H_*(C)=(1+o(1))/(64\log C)$ to the exponent for every sufficiently large fixed $C$. It is conditional on four items of the source, and the threshold in $C$ is not effective.
- **Quantum search, 5 September 2026.** On a graph with at least $4^{K-1}$ vertices, a homogeneous $K$-set can be found and verified with $O(2^K K\log(K/\eta))$ quantum edge queries. See [arXiv 2609.05812](https://arxiv.org/abs/2609.05812).

The index records each result in [results.json](../data/results.json), with `"ours": true`.
