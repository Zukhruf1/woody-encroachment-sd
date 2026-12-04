# Pre-registration record

The hypotheses, tests and model specifications in [`hypotheses.md`](hypotheses.md) were committed to version control
before any data were downloaded or any model was estimated. Two data-forced deviations were added as dated addenda,
also before estimation. This public repository starts from a single release commit, so the development history that
timestamps these steps is not included here. The table below lists the relevant commits from the development
repository (24 commits in total). The full history is available from the author on request.

| Step | Commit | Date and time (UTC+05:00) | Commit message (verbatim) |
|---|---|---|---|
| Hypotheses registered | `64fb63f4bf69763fc3b0a3607ae6a8f3c65cc5f6` | 2026-11-26 15:15:33 | Pre-register hypotheses (before any data or estimation) |
| Addendum (a)–(c) | `c3115390b6d0f380ffb0cf4cc28a5fc98b12ecf6` | 2026-11-27 09:15:09 | HYPOTHESES addendum: data-forced deviations (decided before Part A-D estimation) |
| Addendum (c2) | `3ee8bf1d23f63fa1a89bac7a4d179e8a2a05049f` | 2026-11-27 09:31:49 | HYPOTHESES addendum (c2): main mask = WLFW-style NLCD rule (BpS step reported as sensitivity); LANDFIRE BPS processing |
| First estimation | `378693267b916c6d16193c831c9aba3295583e7f` | 2026-11-27 09:37:44 | [estimation] T3 Part A: validation, H-A1/A2/A3, LISA, M10 triangulation |

The registration was commit 1 of the development history. The two addenda were commits 7 and 11, and the first
estimation commit was commit 13. Every commit that produced an estimate carries the tag `[estimation]` in its message.
The order (registration, then addenda, then estimation) was checked automatically by the development pipeline.

In the commit messages, "T3" is an internal task label (Part A) and "M10" is the label the development pipeline used for
the check called V8 (triangulation) in this release.

## What the addenda changed

- **(a)** The Part C outcome became EQIP practice obligations, because the NRCS file has no contract counts.
- **(b)** "Low infestation" in H-B2 became the NRCS hand-removal scenario, because the schedule has no scenario
  labelled Low.
- **(c)** The rangeland mask changed from NLCD shrub and grassland to the WLFW-style rule, because the registered mask
  drops exactly the land that trees have taken over.
- **(c2)** The LANDFIRE step was dropped from the main mask after it moved the measure away from the WLFW benchmark.
  This was a measurement-validation step, made before any hypothesis test.

The text of each addendum is in [`hypotheses.md`](hypotheses.md).
