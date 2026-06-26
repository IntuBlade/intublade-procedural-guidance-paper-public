# IntuBlade 30-Run Manikin Study Evidence Package - Public Subset

This directory contains a sanitized public subset of the corrected 30-run manikin evidence package.

## Included

- `s1_run_level_supplement_observed.csv`: public run-level supplement with analysis fields and private provenance columns removed.
- `public_run_manifest.csv`: public run IDs, condition codes, replicate numbers, and QC status.
- `condition_protocol.csv`: public condition protocol metadata.
- `analysis/observed_results_summary.md`: public summary of package-level counts and interpretation limits.
- `analysis/observed_results_summary.json`: machine-readable public summary.
- `figures/`: public result figures and condition-level result table.
- `source_media_public/`: representative simulator-airway visual context only.

## Excluded

The public subset does not include raw source exports, full Sheet exports, source videos, screen recordings, report screenshots, correction ledgers with raw metadata, live study Sheets, private implementation repository links, model internals, training data, or validation-build details.

## Boundary

This public subset supports manuscript-facing review of the sanitized evidence chain and figures. It does not support independent reproduction of video-to-JSON extraction, model inference, source-video content verification, computer-vision detection accuracy, clinical efficacy, autonomous guidance, tube-placement confirmation, training effectiveness, or patient-outcome claims.
