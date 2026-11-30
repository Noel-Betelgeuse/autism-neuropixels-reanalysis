# LFP Advanced v2

Run the single code cell in **Run_LFP_Advanced_v2.ipynb**. It mounts Google Drive, creates an isolated Python environment, checks out the archived project inputs at commit `50aba1af2b9e3d0c7bcb20c24833c2e2c062d31a`, checks the numerical implementation and starts the cohort runner. Allow the standard Drive mount when Colab requests it. Results are written under `MyDrive/Reanalysis/Our_Analysis/lfp/spontaneous/LFP_Advanced_v2/runs`. Run the same cell again after a disconnection. The full run reads many compressed LF ranges and can span multiple Colab sessions.

For a local checkout, use Python 3.12, install `requirements.txt`, and run `python runner.py --out /path/to/v2-runs`. Snapshot metadata and the pinned source tables identify 364 probe insertions. A metadata refresh is available with `python metadata.py NEW_DIRECTORY`. Review changes before adopting a new metadata snapshot.

| Component | Outputs |
|---|---|
| Acquisition and audit | Release dataset UUIDs and revisions, AP/LF channel geometry checks, verified contact maps, µV/count, sample-clock transform range, behavioral windows and downsampled calibrated epochs. SHA-256 completion manifests protect each insertion/module. |
| Spectrum | Full PSD from 1–110 Hz, fitted spectrum and background, fit diagnostics, peaks, conditional peak metrics, signed excess power and entropy. Window-count, RMS rejection and common-median-reference sensitivities. |
| Dynamics | Morlet time-frequency maps, window-level events and insertion summaries for burst timing, occupancy and amplitude. Theta/high-gamma PAC with shifted-envelope surrogates where duration and coverage permit. |
| Spike–LFP | Unit-level PPC, cross-window PPC, native and spike-count-matched PLV, preferred angle, histogram counts and spike-field coherence. The field uses an off-site common-median referenced contact. Linked v1 SUA values are keyed by insertion and cluster, with an anatomy-agreement column. |
| Connectivity | Within-probe, depth-oriented bipolar coherence, signed imaginary coherence, wPLI and PLI across simultaneous, disjoint parcels. |
| Statistics | Coverage, omnibus and six pairwise tests, animal-level distributions, bootstrap CIs, deletion sensitivity and approximate standardized MDE. The six contrasts share one BH family within endpoint domain and window length. Sensitivity families are exploratory. |
| Delivery | Per-insertion figures, lower-level data tables, an English report, versioned configuration, status tables and append-only event logs. |

### Execution modes

- `--scope all` is the default. It attempts all 364 insertions, at most 30 windows each for 2 and 4 seconds separately, and independently replays the archived MOs2/3 windows of the first qualifying insertion (UUID order) in each line.
- `--scope pilot --windows 6` exercises the modules on one MOs2/3 insertion per line.
- `--scope motor --windows 10 --lengths 2 --jobs 6` compares one predetermined MOs2/3 insertion per mouse using native and common-median-referenced band power, with and without Tukey rejection. Selection is fixed by UUID before inspecting power. The four preprocessing branches are dependent sensitivities to the same question.
- `--scope legacy` runs the archived animal-level reanalysis without accessing raw IBL data.
- `python verify.py` exercises the phase, power, connectivity, rank statistics, quiet-window, failure-isolation and checkpoint-recovery logic on known inputs.

### Interpreting output

Open `latest_summary.txt` inside a run directory for the latest summary. `processing.jsonl` includes reasons for failed acquisitions and modules. A successful computation can have zero eligible observations. Positive Cliff’s delta means larger values in the second named group. Each mouse contributes once per endpoint. Unit phase angles are retained as circular data. Archived output is read-only input to this runner. A changed analytical configuration creates a new run directory. Use one active writer per run. An interrupted insertion is retried after restart. A validated partial acquisition explicitly records any windows lost after network retries.

The two-second condition has 0.5-Hz bins and only two cycles at 1 Hz. The fourth-second condition can yield no qualifying intervals. Broken upper contacts, gross relative RMS, common reference, local sorted spike contamination and selection of error/reward intervals affect interpretation. See the execution report for what was actually obtained. A mapped line verifies the recorded breeding line, with no individual zygosity asserted. Clinical or mechanistic inferences are outside the scope of these exploratory comparisons.

Sources: IBL Autism release 2025_Q3_Noel_et_al_Autism, doi:10.6084/m9.figshare.30024880. [Release notes](https://docs.internationalbrainlab.org/notebooks_external/2025_data_release_autism_noel.html) · [Raw ephys and clock synchronization](https://docs.internationalbrainlab.org/notebooks_external/loading_raw_ephys_data.html).
The motor scope also runs spectral decomposition, burst and wavelet analysis, spike-field coupling and within-insertion bipolar connectivity across the regions actually traversed by the selected penetrations. Its raw cohort summaries, PSD plots and data products are under the folder named in latest_advanced_summary.txt.
