# Distributed research tasks

[Back to the catalogue](../README.md) · [Open questions](../open-problems/README.md)

Choose a named input and record who checked each step. A discovery can start a review without changing a published bound. The list below is a work queue. No recurring jobs are enabled.

## Review queue

Task | Input | Output that would resolve the task
--- | --- | ---
Check the diagonal lower-bound correction | [Gu, indexed preprint](https://aixiv.online/abs/2612.05603) and [Zenodo version](https://zenodo.org/records/25225793) | Match the exact version, transcribe its quantifiers and inspect the recolouring criterion. Treat the upper-bound script as a separate artifact.
Audit the new fourth-order claim | [Chen v1](https://arxiv.org/abs/2612.25670v1) | Match the log power and probability estimates to the stated construction. Look for revisions and corrections before updating status.
Settle two disputed rows of constant 17a | [Grinsztajn, below 3.792](https://github.com/maaxgrin/ramsey-3792-bound) and [Wang et al., Appendix A.3](https://arxiv.org/abs/2603.15617v2) | The first uses Lemma 14 of Gupta et al. v1, which v2 replaced and an exact replay reports false. The second is a table entry in a benchmark paper, not a stated theorem. Check whether either survives with v2 before listing it.
Replay a Lean endpoint | [Pinned declarations](../data/lean.json) | Start with a small exact value. Record the graph definition, theorem type, upstream commit, Lean toolchain and axiom output. For Grenfell, count the native dependencies separately.
Extend a finite witness | [6-8-137-1](https://www.ramseygraphs.org/graph/6-8-137-1) | Test a 138-vertex candidate. Archive the graph and an independent check, or report the restricted search space and the unsuccessful budget.
Compare shared and isolated runs | [Community search](https://github.com/jackal092927/ramsey-bounds-reproducible/issues/5) | Fix seeds, CPU budgets and the restart policy. Report valid graphs per CPU-hour, duplicate rate and time to the first improvement.

## From discovery to review

1. Search [arXiv](https://arxiv.org/search/?query=Ramsey+numbers&searchtype=title), [Hexagon](https://hexagonmath.org/), [Zenodo](https://zenodo.org/), the [graph repository](https://www.ramseygraphs.org/) and the cited proof repositories. Record old and new version identifiers. A new upload can change an existing theorem.
2. For each claim, identify parameters, quantifiers, direction, rounding, hypotheses and the earlier bound in the same regime. Link a paper page or declaration. Separate candidate values from proved implications.
3. Give an independent checker the immutable source and input, along with a resource budget. Record the commands, environment and outcome. A time limit leaves the claim unresolved.
4. Submit the evidence through the [contribution process](../CONTRIBUTING.md). Keep large logs, model traces and raw runs in the experimental repository. A reviewer can update the public index after reconciling discrepancies.

Each search report should identify the task, source revision, seed, hardware, CPU time, input checksum, output checksum and verifier outcome. Include failed runs when reporting comparative performance.
