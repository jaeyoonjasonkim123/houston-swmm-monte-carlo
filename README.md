# Houston SWMM | Inlet clogging and Monte Carlo pilot

A reproducible hydraulic modeling case study for Magnolia Park, Houston, Texas. This repository contains EPA Storm Water Management Model (SWMM) input files, the rainfall used in the pilot, Python scripts, archived hydraulic results, and outputs from 256 additional SWMM runs. The study supports preliminary research on stormwater pathways and uncertainty in urban drainage systems.

![Magnolia Park SWMM model](figures/Houston_SWMM_Model.png)

*Network rendered from the baseline SWMM input, including the 48 subcatchments, 77 links, 31 inlet assignments (23 plotted inlet positions), and three modeled outfalls. ST4 is street segment 4. Coordinates are the model's schematic coordinates, without a geographic basemap.*

## 1. Open the model

1. Install [EPA SWMM 5.2](https://www.epa.gov/water-research/storm-water-management-model-swmm).
2. Download this repository as a ZIP and extract it.
3. Open [output/qa_05_0/model.inp](output/qa_05_0/model.inp) in SWMM. Keep [Gage1.dat](output/qa_05_0/Gage1.dat) in the same directory.
4. Run a copy of the model to avoid overwriting the retained report. Other inlet clogging scenarios are in [output/qa_05_50](output/qa_05_50/) and [output/qa_05_80](output/qa_05_80/).

The simulation spans September 16–20, 2019. The baseline model covers approximately 105.655 acres. It uses dynamic-wave routing, a one-minute reporting interval, a maximum routing step of 5 seconds, and 32 maximum iterations. Thirty-one inlet assignments represent 43 inlet units.

## 2. Fixed-clogging simulations and archive comparison

Three scenarios use identical rainfall, with uniform inlet clogging of 0%, 50%, or 80%. The reconstruction of the earlier runs uses the archived 15-second routing-step settings in `output/all_*`. The retained archive and reconstructed runs are compared over September 18, 2019, 00:00–06:00 (361 one-minute records, local model time).

| Uniform inlet clogging | Archived peak ST4 flow (ft³/s) | Archived peak system outflow (ft³/s) |
|---:|---:|---:|
| 0% | 2.843 | 2.856 |
| 50% | 4.223 | 2.926 |
| 80% | 5.843 | 3.158 |

All six reconstructed peaks agree with the earlier archive within 0.24% relative error. The original execution environment and exact historical configuration are incomplete, so the reconstruction is approximate. The two peak metrics can occur at different times. At 80% uniform clogging, the archived ST4 peak increased 105.5%, while peak modeled outflow increased 10.6%.

![Archived hydraulic response](output/Figure_1.svg)

## 3. Monte Carlo pilot

The December 2026 pilot ran EPA SWMM 5.2.0 from Python **256 times** (128 realizations in each of two dependence scenarios), using the same rainfall event and the baseline network.

- **Shared clogging:** one uniform draw between 0 and 80% is assigned to all 31 inlet assignments.
- **Independent clogging:** each assignment receives its own uniform draw over the same range.
- Draws are paired across the two scenarios using the same first random number within each pair. NumPy's PCG64 generator uses seed `20261216`.
- All other model parameters are held fixed. The two designs illustrate alternative spatial-dependence assumptions; they are not calibrated field distributions.

| Metric | Shared (128 runs) | Independent (128 runs) |
|---|---:|---:|
| Median peak ST4 flow (ft³/s) | 3.668 | 3.803 |
| 95th percentile peak ST4 flow (ft³/s) | 5.619 | 5.064 |
| 95th percentile peak system outflow (ft³/s) | 3.149 | 3.012 |

![Monte Carlo pilot results](figures/Monte_Carlo_Peaks.png)

The earlier workbook generated 1,000 resampled pairs from 7,198 simulated-flow records. Those were not 1,000 additional SWMM solver runs. This repository retains the aggregate record counts and the new 256 actual solver runs.

## 4. Data and code

| Path | Contents |
|---|---|
| [source/](source/) | Four portable input model versions, rainfall, selected archived time series, and provenance with SHA-256 digests |
| [scripts/](scripts/) | Model preparation, SWMM engine calls, numerical checks, Monte Carlo inputs and analysis |
| [output/inputs.csv](output/inputs.csv) | All 256 sets of 31 clogging percentages |
| [output/pilot.csv](output/pilot.csv) | Per-run simulation results, settings, input hashes, peaks, mass balance and convergence diagnostics |
| [output/events_csv.zip](output/events_csv.zip) | Event-window time series for each of the 256 actual runs |
| [output/quantiles.csv](output/quantiles.csv) | Distribution summaries |
| [output/sampling_error.csv](output/sampling_error.csv) | Paired bootstrap assessment of Monte Carlo sampling error |
| [output/peak_comparison.csv](output/peak_comparison.csv) | Historical, reconstructed, and routing-step scenario peaks |
| [output/agreement.csv](output/agreement.csv) | Reproduction error across the historical records |
| [output/stability.csv](output/stability.csv) | Time-step and continuity diagnostics |
| [output/topology.csv](output/topology.csv) | Model-version and network statistics |
| [output/local_errors.csv](output/local_errors.csv) | Local continuity errors and flooding losses |
| [figures/](figures/) | Figures rendered from the input geometry and retained simulation outputs |

The historical time series and simulation outputs use cubic feet per second for flows, inches per hour for rainfall, and acre-feet for cumulative volumes. The archived reports omit repetitive per-object time series but preserve the diagnostic and network summaries. The selected event series are distributed separately as CSVs. Original source filenames are documented in `source/sources.json`. Proprietary basemaps, executables, original workbook and unrelated research files are not included.

## 5. Reproduce the results

Use Python 3.12 and NumPy 2.3.5. To check integrity and independently check the saved numbers and regenerate figures without installing SWMM:

```bash
python -m pip install -r requirements.txt
python reproduce.py
python verify_results.py
python scripts/network_figure.py
python scripts/monte_carlo_figure.py
```

To run the hydraulic solver itself, obtain the 64-bit EPA SWMM 5.2.0 solver DLL and point the script to it (Windows PowerShell example):

```powershell
python reproduce.py --rerun ../Houston_SWMM_reproduced --dll "C:\SWMM\swmm5.dll" --workers 4
```

The exact archived DLL has SHA-256 `4d2af1b7c758c8f6682969c8187f089f2ed0c1632d50f6cb3891d91fafe517df` (case-insensitive). The default checks the hash; an alternative compatible SWMM 5.2 library can be tested by explicitly passing `--allow-compatible-engine`. Such runs can differ in numerical results and may fail the reproduction checks. The distributed DLL is not included; obtain the solver from EPA. A two-draw-per-design test can be requested with `--draws 2`. Full reproduction defaults to 128 per design and writes to a **new** working folder. The prior solver runs used Windows. The saved-data audit is independent of the solver and has also been run on Linux.

## 6. Scope and limitations

This pilot demonstrates model reconstruction, repeated hydraulic simulation, and analysis of uncertainty under assumed clogging distributions. The drainage boundary and actual outfall connections still require verification. SWMM reports that about 92% of wet-weather inflow in the baseline five-day run leaves the numerical network as flooding loss; its subsequent path has not been established. Do not interpret system outflow as a validated stream discharge. There are no pollutants in this model. Contaminant transport, water-quality calibration, and AI surrogate evaluation are future research. The model should not be used for flood forecasting, operational design, or regulatory decisions without further validation.

## References

- Kim, J., Thomas, A. J., & Ham, Y. (2024). Visual Data-Driven Digital Twin Modeling Framework for Improving the Resilience of Urban Drainage Infrastructure Systems. *Computing in Civil Engineering 2023*, 396–403. https://doi.org/10.1061/9780784485224.048
- Patel, P. D. (2023). *Analysis of the Performance of Storm Drain Inlets Under the Effect of Clogging Near a Construction Job Site*. M.S. thesis, Texas A&M University.
- Rossman, L. A., & Simon, M. A. (2022). *Storm Water Management Model User’s Manual, Version 5.2*. EPA/600/R-22/030. https://www.epa.gov/system/files/documents/2022-04/swmm-users-manual-version-5.2.pdf

Prepared as preliminary research documentation, December 2026. Refer to the cited work for the historical methodology. No license is asserted for third-party source materials.
