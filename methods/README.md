# Proof methods

[Back to the catalogue](../README.md)

## Two ways to improve a diagonal bound

The classical estimate $R(s,t)\le R(s-1,t)+R(s,t-1)$ splits one neighbourhood into two colours. For diagonal upper bounds, improvements can come from keeping information about the density between sets. In the [book method](https://annals.math.princeton.edu/2026/203-3/p04), a monochromatic spine has a large common neighbourhood. [Gupta et al.](https://arxiv.org/abs/2407.19026v2) recast the argument as an induction. [Lu and Wang](https://arxiv.org/abs/2609.14525v1) study what can be achieved while retaining one set.

In the other direction, a random colouring gives a first-moment bound by estimating the expected number of monochromatic cliques. [Spencer](https://doi.org/10.1016/0097-3165(75)90071-0) exploits which events depend on common edges. A factor of two outside the exponential changes the number of vertices at each fixed order but leaves the limiting exponential rate unchanged.

## Reading a numerical proof

[Grenfell v3](https://hexagonmath.org/pdf/2612.04268v3) uses a profile $F$ and the ratio $\lambda=\ell/(k+\ell)$. If a uniform argument proves

$$\log(R(k,\ell)-1)\le(k+\ell)F(\lambda)+O(1),$$

then the diagonal root bound is at most $\exp(2F(1/2))$. A candidate minimizing the midpoint still needs an argument that every local inequality applies, every interval is covered and the induction closes. Check those implications separately from the numerical evaluation. The [Lean index](../formalizations/README.md) points to the final declarations.

## Reading a finite certificate

An explicit graph is a lower-bound witness. Excluding all graphs at a given order is an upper-bound problem. A SAT proof eliminating one class of extensions only covers that class unless a separate argument shows completeness. For graph search, keep the failed searches, seeds and resource budgets with the [experimental project](https://github.com/jackal092927/ramsey-bounds-reproducible/tree/main/distributed). Record checkable claims here.
