# Contributing a result

Start with one claim and a source a reader can inspect. An issue can flag a new paper or a correction. For a catalogue change, edit the JSON, regenerate the pages and include the relevant theorem number, version or graph ID in the pull request.

## Evidence guide

| Dimension | How to read it |
| --- | --- |
| Journal | The citation has a journal publication. This is the publication record for the paper. Publication does not certify separate software. |
| Preprint | The linked version is a preprint. A journal reference can be added when confirmed. |
| Project | A public repository or author announcement supplies the statement. |
| Graph database | The source identifies an explicit graph. Database moderation and journal refereeing are separate processes. |
| Lean | The linked file contains the declaration. An audit script shows what a build is expected to check. An audit output records an upstream run. |
| Replayed | Both forbidden patterns were exhaustively excluded here for the pinned graph. This label covers that graph only. |

Source dates refer to the cited version, paper, announcement or graph listing. A year or month alone signals coarser dating. For classical exact values the formalization date says when the Lean work appeared. Earlier discovery dates are a separate bibliographic question.

## Adding a record

1. Edit [data/results.json](data/results.json). Use a unique lowercase ID, source date, section, kind, authors, title, HTTPS URL, publication type, a LaTeX claim without outer dollar signs and a short scope note. Cite the exact source revision when possible. The optional `also` field links a second source.
2. For a finite bound set `parameters` to the two clique sizes in ascending order and `value` to the bound. Use a separate row for each direction. A graph ID encodes the parameters, order and serial number. A lower bound from a graph must equal its order plus one.
3. For Lean, add a matching ID to [data/lean.json](data/lean.json) with a full commit, relative source path and exported name. Record whether the author or an audit supplies the dependency information. Leave `replayed` false until a separate replay receipt format is implemented. A successful rebuild report should include the toolchain, pinned dependencies, exact commands, theorem type, axioms and log digest.
4. To record a graph check, download the public graph6 record, inspect its provenance and run `scripts.witness.evaluate` on the bytes. Save the returned fields and ISO check date in [certificates/replays.json](certificates/replays.json). Then re-run the command below. A timeout is unresolved. Preserve earlier records if a later graph improves a bound.
5. For a new upper or lower bound on the diagonal base, or a new bound for $R(3,t)$ or $R(4,t)$, also add a point to [data/progress.json](data/progress.json). Give the result ID, the numeric value and the date the bound first appeared in public. Explain in `dating` when that date differs from the cited version. Set `"slack": true` when the value carries an $o(1)$, as in $(\log t)^{2+o(1)}$, so that an exact bound with the same value counts as an improvement. For a lower bound that keeps the base, say in `gain` what changed. A result marked `"status": "conditional"` in results.json is drawn with a dashed outline and never counts as a record. The maintainers' own results carry `"ours": true`. A diagonal result enters the tables and the charts once it is refereed (`"publication": "journal"`) or has a pin in lean.json. Until then the README lists it under the table it would join. The script marks records itself and redraws the charts, the website data and the README tables.
6. Keep estimates with missing hypotheses, disputed arguments and unexamined leads in the [review queue](research-agenda/README.md). Spell out any dependency on another result. Include a public reference and the question to settle.

```sh
python3 scripts/catalogue.py --write
python3 scripts/progress.py --write
python3 scripts/catalogue.py
python3 scripts/progress.py
python3 -m unittest discover -s tests -v
# Optional, downloads the external witnesses
python3 scripts/witness.py --fetch
```

The website in [site](site/index.html) reads only generated data. [Publishing](docs/PUBLISHING.md) explains how it goes live. To refresh the share image and video in [assets](assets/descent.svg), see the header of [media.js](scripts/media.js). The offline checks validate data consistency, local links and the small-graph solver. They cannot establish a theorem, confirm journal status or rerun Lean. Networked graph checks are opt-in. Link external work with attribution and respect the source terms. Please keep unpublished work and private repository links out of issues and pull requests.
