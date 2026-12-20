# Awesome Ramsey Numbers

A curated guide to two-colour graph Ramsey bounds, formal proofs and reproducible computations.

**20 December 2026** · [Bounds](diagonal/README.md) · [Lean proofs](formalizations/README.md) · [Graph checks](certificates/README.md) · [Contribute](CONTRIBUTING.md)

$R(s,t)$ is the smallest number of vertices that forces a clique of size $s$ or an independent set of size $t$. This collection tracks what a paper claims, how to find the proof and which computations have been repeated here. It is a selection of results, with room for independent proofs and historical improvements.

## Start here

Question | Where to look
--- | ---
How did the diagonal upper bound fall below four? | [Diagonal upper and lower bounds](diagonal/README.md) follow the argument from the classical recursion to recent descent methods.
How close are the bounds when one parameter is fixed? | [Off-diagonal bounds](off-diagonal/README.md) compare constants for $R(3,t)$ and logarithmic factors for $R(4,t)$.
What does a particular witness establish? | [Finite bounds](finite/README.md) and [replay instructions](certificates/README.md) connect each graph to an inequality.
Which Lean declaration proves the claim? | [Formalizations](formalizations/README.md) link to pinned source files and distinguish native evaluation from standard axioms.
How hard is it to find or certify a homogeneous set? | [Complexity](complexity/README.md) separates search, resolution and zero-error communication.
What can I work on next? | [Open problems](open-problems/README.md) · [Proof methods](methods/README.md) · [Research tasks](research-agenda/README.md)

## Five results worth reading together

| Result | Why it matters | Evidence |
| --- | --- | --- |
| $R(k,k)\le(4-\varepsilon)^k$ | The first exponential improvement over Erdős and Szekeres. | [Campos et al., Annals of Mathematics](https://annals.math.princeton.edu/2026/203-3/p04) |
| $R(k,k)<2.9921^k$ eventually | Swarm Math supplies a proof from the graph definition and a recorded three-axiom audit. | [Project](https://github.com/wamlat/swarm-math/tree/f1ae579423838533405f9c3c84d616667760427a/diagonal-ramsey-2.9921) · [Lean index](formalizations/README.md) |
| $\limsup R(k,k)^{1/k}\le e^{1.092746}<2.982453$ | Grenfell’s third revision builds on the previous proof. Its audit includes eight compiler-backed checks. | [Preprint, v3](https://hexagonmath.org/pdf/2612.04268v3) · [Author audit](https://github.com/macklpgr/ramsey-pooled-prices/blob/7d6658d7ac5511deeae0b3347d764a5555c1f050/revision3/output/final-audit.txt) |
| $R(k,k)\ge(\sqrt{2}/e+o(1))k2^{k/2}$ | Spencer’s local lemma argument illustrates the gap in exponential bases. | [Spencer, JCTA](https://doi.org/10.1016/0097-3165(75)90071-0) |
| $R(6,8)\ge138$ | A 137-vertex graph is small enough to verify independently with a short program. | [Hamilton’s graph](https://www.ramseygraphs.org/graph/6-8-137-1) · [Replayed here](certificates/README.md) |

Journal publication, a preprint, a formal proof and an independent check answer different questions. The [evidence guide](CONTRIBUTING.md) explains the labels. No Lean project has been rebuilt for this snapshot.

## Check a graph in one command

With Python 3.10 or later, run this from the repository root. It downloads one public graph, verifies the digest and searches both colour classes.

```sh
python3 scripts/witness.py --fetch 6-8-137-1
```

The expected output is `PASS 6-8-137-1  R(6,8) >= 138`. A timeout yields `UNKNOWN`. [Offline replay](certificates/README.md) is also supported.

## Data and related projects

- [Results](data/results.json), [Lean pins](data/lean.json) and [graph receipts](certificates/replays.json) drive the topic pages. Run `python3 scripts/catalogue.py` to check them without network access.
- [Small Ramsey Numbers](https://doi.org/10.37236/21) is Radziszowski’s dynamic survey. [Ramsey Graph Repository](https://www.ramseygraphs.org/) hosts labelled witnesses. [Leaps in Bounds](https://github.com/daniel-munro/leaps-in-bounds) tracks historical numerical progress.
- [Optimization Problems 17a](https://teorth.github.io/optimizationproblems/constants/17a.html) and [17b](https://teorth.github.io/optimizationproblems/constants/17b.html) track asymptotic constants and the qualifications attached to them.
- [Reproducible Ramsey analysis](https://github.com/jackal092927/ramsey-bounds-reproducible) is the companion research repository. Its [community guide](https://github.com/jackal092927/ramsey-bounds-reproducible/blob/main/distributed/COMMUNITY.md) covers search experiments and submissions.
