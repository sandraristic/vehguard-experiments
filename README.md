# VehGuard Experiments

**Freshness and Availability in Browser-Based Automotive Telemetry**

Developed by **Sandra Ristić**

## Overview

VehGuard Experiments is a research repository accompanying the study *Freshness–Availability Trade-offs in Automotive Telemetry: A Browser-Based Empirical Evaluation of Timeout Policies*.

The repository provides experimental datasets, research methodology, numerical validation tools, statistical analysis scripts, and supporting documentation for investigating telemetry freshness and availability in browser-based automotive interfaces.

The experiments were conducted using VehGuard Lab, a custom-developed research platform designed to simulate vehicle telemetry, communication disturbances, and alternative telemetry acceptance policies.

### Research at a Glance

| Metric | Value |
| --- | ---: |
| Experimental trials | 236 |
| Experimental configurations | 23 |
| Telemetry signals | 7 |
| Freshness policies | 3 |
| Validated metric records | 14,868 |
| Numerical comparisons | 178,416 |
| Numerical mismatches | 0 |

## Research Motivation

Automotive telemetry interfaces rely on timely information to represent the state of a vehicle. However, an active connection does not necessarily guarantee that the displayed information remains up to date.

Communication disturbances, delayed messages, missing updates, and repeated samples may cause outdated telemetry to remain visible. Although freshness validation can reduce exposure to stale information, restrictive acceptance policies may also suppress data that remain sufficiently fresh.

This research investigates the relationship between these competing objectives through controlled browser-based experiments. Its primary contribution is an empirical characterization of freshness and availability trade-offs rather than the introduction of a new freshness detection algorithm.

## VehGuard Lab

VehGuard Lab is a browser-based research platform developed to support the investigation, visualization, and evaluation of automotive telemetry behavior under controlled communication disturbances.

The platform combines an interactive vehicle simulator with a dedicated experimental environment, allowing telemetry policies to be evaluated under matched and reproducible conditions.

### Technology Stack

- Next.js (Pages Router)
- JavaScript
- React
- Material UI
- MobX
- Node.js
- WebSocket
- IndexedDB
- Python

### Application Features

| Workspace | Description |
| --- | --- |
| Command Center | Central overview of the simulation environment, telemetry status, and research tools. |
| Start Here | Guided introduction to the platform and its experimental capabilities. |
| Vehicle Cockpit | Interactive visualization of vehicle telemetry, source ages, and policy-dependent data availability. |
| Security Laboratory | Exploration of synthetic driving scenarios and communication disturbances. |
| Research Laboratory | Configuration and execution of controlled experiments, policy comparisons, and evidence exports. |
| Research Validation | Numerical recalculation of experimental metrics using a separate Python implementation. |
| Experiment History | Local storage, inspection, and export of previously conducted experiments. |
| About the Research | Overview of the research objectives, methodology, and scientific scope. |

The interactive simulator and the controlled experimental benchmark serve different purposes. While the application supports WebSocket-based telemetry, the reported experiments rely on generated traces to ensure matched inputs across policies.

The application is maintained separately from this experimental repository. Source snapshot information and execution-provenance limitations are documented in `documentation/source_snapshot.txt`.

## Telemetry Freshness Policies

The research evaluates three telemetry acceptance policies.

### Connection-Only Validation

An existing telemetry sample remains available while the simulated connection is operational, regardless of its source age.

### Common Timeout

Each telemetry signal is evaluated independently against a common maximum source-age threshold. Samples exceeding this threshold are withheld.

### Signal-Specific Timeout

Each signal has an individual acceptance threshold determined by its configured update period and a timeout multiplier.

The main experimental configuration uses a common timeout of 1,500 milliseconds and a signal-specific multiplier of 3.

The reference freshness budgets used for evaluation are hypothetical experimental parameters and should not be interpreted as established automotive safety requirements.

## Experimental Design

The experimental evaluation consists of three complementary series.

| Experimental series | Configurations | Paired seeds per configuration | Trials |
| --- | ---: | ---: | ---: |
| Main evaluation | 7 | 10 | 140 |
| Threshold sensitivity | 10 | 3 | 60 |
| Delay sensitivity | 6 | 3 | 36 |
| **Total** | **23** | | **236** |

Each trial evaluates all three telemetry policies using the same generated input sequence.

### Evaluated Telemetry Signals

- Vehicle speed
- Steering angle
- Acceleration
- Driving assistance status
- Battery state
- Temperature
- Estimated driving range

### Communication Disturbances

- Stale-sample repetition
- Signal suppression
- Fixed additional delivery delay
- Simulated connection loss

Each trial lasts 12 seconds, including a 3-second warmup period. Communication disturbances are introduced between the fourth and eighth seconds in fault trials.

The main evaluation uses ten paired seeds per configuration. Supplementary sensitivity experiments use three paired seeds and are interpreted as exploratory analyses. Seeds reused across configurations are not treated as independent replications.

Pilot experiments are excluded from the reported results.

## Evaluation Metrics

The evaluation focuses on two complementary measures.

**Stale exposure** represents the cumulative duration during which reference-stale telemetry remains accepted by a policy.

**Fresh-data withholding** represents the duration of reference-fresh information rejected by a policy, expressed both as an absolute duration and as a percentage of reference-fresh time.

For connection-loss experiments, durations are aggregated across all seven signals and expressed in signal-milliseconds. Fresh-data withholding percentages are calculated using pooled reference-fresh durations.

Additional metrics characterize the timing of data suppression and restoration.

## Key Findings

Selected results from the main experimental evaluation are presented below.

| Scenario | Policy | Mean stale exposure | Fresh data withheld |
| --- | --- | ---: | ---: |
| Speed repetition | Connection-only | 3816.10 ms | 0.00% |
| Speed repetition | Common timeout | 1266.28 ms | 0.00% |
| Speed repetition | Signal-specific | 0.00 ms | 1.61% |
| Battery repetition | Connection-only | 2924.64 ms | 0.00% |
| Battery repetition | Common timeout | 0.00 ms | 11.25% |
| Battery repetition | Signal-specific | 816.38 ms | 0.00% |
| Connection loss | Connection-only | 395.00 signal-ms | 15.57% |
| Connection loss | Common timeout | 0.00 signal-ms | 19.58% |
| Connection loss | Signal-specific | 8.34 signal-ms | 15.57% |

The results demonstrate signal-dependent trade-offs between freshness and availability under the evaluated conditions. No single tested policy simultaneously minimizes both stale exposure and fresh-data withholding across all configurations.

None of the 42 planned paired statistical comparisons reached statistical significance following Holm correction. The minimum adjusted p-value was 0.08203125. These findings are therefore interpreted descriptively and do not establish statistical equivalence or universal policy superiority.

A supplementary timing sensitivity analysis examined the effect of excluding observation intervals longer than 50, 100, and 150 milliseconds. The reported mean policy ordering remained unchanged across all 23 configurations at the primary reference scale.

This post hoc analysis assesses the sensitivity of the reported outcomes to long observation intervals rather than estimating the behavior of a faster browser.

## Numerical Validation

A separate Python implementation was developed to recalculate experimental metrics from the recorded browser observations.

The validation process includes:

- Verification of experimental evidence checksums.
- Reconstruction of compact experimental records.
- Semantic comparison with the original observations.
- Numerical integration of observation intervals.
- Recalculation of per-signal evaluation metrics.
- Comparison with the exported experimental results.

The consolidated verification report records successful checks across all 236 experimental trials, covering 14,868 metric records and 178,416 numerical comparisons, with no detected mismatches.

These checks establish numerical consistency between the available observations and reported metrics. They do not constitute an independent third-party replication of the experiments.

## Repository Structure

| Path | Description |
| --- | --- |
| `validate_signals.py` | Python numerical validator. |
| `vehguard_review_final/` | Evidence decoder, manifest, reproduction scripts, and consolidated verification report. |
| `vehguard_revision/` | Statistical analysis scripts, experimental results, timing analyses, and research protocol. |
| `vehguard_*_validation.json` | Validation reports for the individual experimental series. |
| `documentation/` | Experimental environment and source provenance documentation. |
| `vehguard-experimental-data-v1.0.0.zip` | Complete original and compact experimental datasets. |
| `requirements.txt` | Python dependencies required for numerical analysis. |
| `SHA256SUMS.txt` | Checksums for experimental evidence verification. |

The original directory structure is preserved to maintain compatibility with the supplied analysis and validation scripts.

## Experimental Data

The complete experimental evidence is distributed in the compressed archive:

`vehguard-experimental-data-v1.0.0.zip`

The archive contains both the original JSON exports and their compact representations for all three experimental series.

Extract the archive into the repository root:

```bash
unzip vehguard-experimental-data-v1.0.0.zip
```

The compact evidence format preserves the semantic content of the original experimental records. Reconstructed JSON files are semantically equivalent but not necessarily byte-identical to the original exports.

The original JSON files should remain in the repository root, while the compact evidence files should be located in `vehguard_review_final/`.

## Reproducing the Results

### Requirements

- Python 3.12 or later
- Python dependencies listed in `requirements.txt`
- Experimental evidence extracted into the repository root

The exact historical Python dependency versions have not been established.

### Environment Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Evidence Integrity Verification

```bash
sha256sum -c SHA256SUMS.txt
```

This command verifies the cryptographic checksums of the original and compact experimental evidence files.

### Complete Numerical Verification

```bash
python vehguard_review_final/full_check.py
```

The verification script checks evidence hashes, reconstructs compact experimental records, compares their semantic content, and recalculates the experimental metrics.

The generated report is available at:

`vehguard_review_final/full_study_check.json`

### Statistical Analysis

```bash
python vehguard_revision/analyze.py .
```

The analysis produces descriptive statistics, paired statistical comparisons, Pareto evaluations, and timing sensitivity results.

The primary result files are located in `vehguard_revision/`:

- `descriptive.csv`
- `paired_comparisons.csv`
- `pareto.csv`
- `trial_metrics.csv`

Running the analysis regenerates the result files. A fresh repository checkout is recommended when comparing reproduced results with the recorded outputs.

### Decoding Individual Datasets

The compact main experimental dataset can also be reconstructed separately:

```bash
python vehguard_review_final/evidence_codec.txt decode vehguard_review_final/main_evidence.txt decoded_main.json
```

## Experimental Environment

The available research workstation was documented retrospectively.

| Component | Specification |
| --- | --- |
| Operating system | Ubuntu 22.04 LTS |
| Architecture | x86-64 |
| Processor | Intel Core i7-1165G7 |
| Physical cores | 4 |
| Logical threads | 8 |
| System-visible memory | 15 GiB |
| Node.js | 24.x |
| Yarn | 1.22.21 |

The exact historical application build and dependency versions could not be independently established. The available source snapshot is identified through cryptographic hashes.

## Scientific Scope and Limitations

The research is conducted within a controlled browser-based simulation environment using synthetic vehicle telemetry and hypothetical freshness budgets.

Browser measurements are based on observed Document Object Model (DOM) states rather than physical screen rendering.

The reported experiments do not evaluate real vehicle networks, message authentication, driver behavior, production automotive systems, or operational vehicle safety.

The findings should therefore be interpreted within the evaluated experimental configurations rather than generalized to all automotive telemetry systems.

Numerical verification establishes consistency between the available experimental observations and calculated metrics. It does not establish trace authenticity or confirm the exact historical execution build.

## Author

**Sandra Ristić**

Software Development and Applied Research

Developer of the VehGuard Lab research platform.

Research interests include:

- Frontend Software Engineering
- Empirical Software Engineering
- Automotive Telemetry
- Machine Learning
- Software Reliability

## Associated Research

**Freshness–Availability Trade-offs in Automotive Telemetry: A Browser-Based Empirical Evaluation of Timeout Policies**

This repository provides the experimental evidence, numerical verification tools, and analytical materials associated with the study.

## Citation

If you use the datasets, experimental results, figures, methodology, or research materials provided in this repository, please acknowledge the original author and cite the source repository.

A suggested citation for the research materials is:

> Ristić, S. (2026). VehGuard Experiments: Freshness and Availability in Browser-Based Automotive Telemetry. GitHub repository.

When referencing the experimental materials, identify the specific repository commit or version used to ensure traceability.

Formal publication details will be added when available.

## License

Copyright © 2026 Sandra Ristić.

The experimental datasets, research documentation, figures, and analytical results are licensed under the [Creative Commons Attribution 4.0 International License (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).

You are free to:

- **Share:** Copy and redistribute the research materials in any medium or format.
- **Adapt:** Modify, transform, and build upon the research materials for any purpose, including commercial use.

Under the following conditions:

- **Attribution:** Appropriate credit must be given to the original author, Sandra Ristić.
- **Source:** A reference or link to the original repository must be provided.
- **License:** A link to the CC BY 4.0 license must be included.
- **Changes:** Any modifications to the original materials must be clearly indicated.

Attribution must not imply endorsement by the original author.

Software source code and executable scripts are subject to separate licensing terms. This license statement does not grant additional permissions for software components.

For the full license terms, visit:

https://creativecommons.org/licenses/by/4.0/

---

**VehGuard Experiments | Automotive Telemetry Research | Sandra Ristić | 2026**

