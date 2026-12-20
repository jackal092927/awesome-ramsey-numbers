# Open questions and search targets

[Back to the catalogue](../README.md)

## Asymptotic questions

- **Diagonal growth.** Does $R(k,k)^{1/k}$ converge? The [diagonal catalogue](../diagonal/README.md) uses a limsup. An improvement to an upper bound alone does not settle convergence.
- **Triangle versus clique.** Can one close the gap between the constants $1/2$ and $1$ for $R(3,t)\log t/t^2$ in the [cited estimates](../off-diagonal/README.md)? Check the [constant tracker](https://teorth.github.io/optimizationproblems/constants/17b.html) before starting.
- **Proof complexity.** Which lower bounds apply to certifying a fixed graph, and which apply to the universal Ramsey formula? [Compare the two encodings](../complexity/README.md) before proposing an algorithmic consequence.

## Finite targets

The following orders are one vertex beyond the checked inputs in this snapshot. They are candidate experiments. Consult the live cell before spending compute.

Pair | Replayed order | Next order | Lower bound if successful
--- | ---: | ---: | ---:
[3,13](https://www.ramseygraphs.org/cell/3/13) | 60 | 61 | 62
[3,17](https://www.ramseygraphs.org/cell/3/17) | 92 | 93 | 94
[3,18](https://www.ramseygraphs.org/cell/3/18) | 100 | 101 | 102
[4,15](https://www.ramseygraphs.org/cell/4/15) | 163 | 164 | 165
[6,8](https://www.ramseygraphs.org/cell/6/8) | 137 | 138 | 139

A one-vertex extension may fail even when a different graph exists at the larger order. Record the exact neighbourhood restrictions imposed by the search. [Research tasks](../research-agenda/README.md) describes how to hand off a candidate.
