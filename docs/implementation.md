# Implementation and release workflow

The local application serves 65 frozen estimators and prepared confidence intervals when the verified inference bundle is installed. The public source export can be built and tested independently of that deployment.

## Supplementary uncertainty implementation

- [x] Preserve the 65 existing point-model bindings and restrict day 0 to context / positive checkpoints to process.
- [x] Implement positive within-court Cox/forest/KM weights and ordinary whole-block AFT resampling, joint AFT refits and weighted KM curves.
- [x] Implement near-ridge joint Cox coefficient/Breslow influence, retaining baseline cross-time and coefficient-baseline covariance; verify against weighted finite differences.
- [x] Implement strict-KKT weighted elastic-net/LASSO Breslow refits at frozen settings. Native point fits remain unchanged; the weighted solver is supplementary only.
- [x] Export exact compact forest tree/leaf state and verify arbitrary-profile predictions against native forests.
- [x] Implement interval bounds on the displayed daily grid, monotone shape closure, probability limits and median inversion with unbounded endpoints. Zero empirical variance at positive times is not reported as certainty.
- [x] Implement resumable, hash-bound, resource-limited fitting and exact fit deduplication: 65 descriptors reduce to 29 distinct fits (13 Cox, 6 forests, 5 AFT, 5 KM).
- [x] Implement all-model scientific release gating, separate profile coverage checks, source/config/version proofs and fail-closed export. Earlier failed pointwise checks remain in one canonical receipt.
- [x] Add read-only API/UI interval support, complete deployed-asset bindings, separate bounded forest/small-state caches and stale-provenance rejection.
To prepare an inference bundle:

1. Complete independent known-truth checks for every deployed method/profile and both declared dependence scenarios.
2. Produce every required resample and assemble all 65 interval bindings.
3. Verify actual interval assets, isolated deployment, frozen prediction parity, bounds and cold/warm latency.
4. Verify the complete bundle before distributing it to authorized users.

The current machine-readable release state is in `data/catalog.json`. `scripts/check_runtime.py --hashes` prints that state while checking the full deployed assets. The application consumes completed state and never performs these fitting steps.

The current specification is `runtime/config/uncertainty.json`; the canonical authored package is the study's `code/court_survival/uncertainty/`. Generated runtime code is distributed here so deployment needs no outside project files. Offline reproduction/preparation deliberately requires the original research development data; ordinary startup, predictions and tests do not.

## Release verification

The corrected AFT envelope passed independent confirmation using seeds 20261801–20261804: 100 datasets per dependence scenario, 199 resamples per dataset, 104 method/profile/window results, no fitting failures and no fully uninformative regular profiles. Source and configuration bindings passed. Earlier failed candidates, including the joint-curve gate, remain in the operating-check receipt. The supported claim is approximate pointwise survival and median estimation uncertainty.

Production verified all 3,791 required states, including 1,194 forest draws. The packaged app passed 80 prediction checks covering all 65 estimators and every shared KM window. The checks blocked access to project files outside the repository, matched the original model hashes and curves, and confirmed informative bounds containing the original predictions for the test profiles. The runtime manifest binds 1,398 files, including 1,273 model and state files tracked in Git LFS.

The canonical scientific suite passed 486 tests after the AFT integration. The released bundle passed 97 backend tests; the frontend passed 10 tests and the production build. Software tests verify numerical and deployment behavior; the independent operating checks provide the separate statistical evidence.

## Observed request times

Measured on the Windows development PC for the day-30, 90-day fixture. Each family used a fresh Python process and two repeat requests; the OS file cache was left in place. These measurements cover inference, including first model loading, after application setup.

| Model | First request | Repeat requests |
| --- | ---: | ---: |
| Coxnet | 1.57 s | 0.024–0.025 s |
| Survival forest | 22.89 s | 0.422–0.423 s |
| Kaplan–Meier | 0.52 s | 0.001–0.002 s |
| Log-logistic AFT | 2.13 s | 0.159–0.164 s |

The measured forest request peaked at 5.33 GiB of resident memory. The single-process check across all models peaked at 7.56 GiB. The deployed app uses the saved state and performs no fitting.
