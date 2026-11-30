# Intertrial wheel-still LFP in four Angelaki mouse lines

## Abstract

This all run analyzed released IBL recordings and archived insertion summaries. The independent unit for genotype inference was the mouse. The MOs2/3 endpoint was selected in the earlier analysis and is exploratory in this cohort.

## Methods

Legacy power was reconstructed as the median of insertion estimates within mouse. Identical region/subregion hypotheses were removed after comparing insertion identities, contact counts and values. Subject line and sex came from the public Alyx subject records. An unknown line was excluded from new genotype inference. A line documents cohort assignment and does not establish individual zygosity.

Four-group Kruskal–Wallis and six two-sided Mann–Whitney contrasts required at least five independent mice in each participating group. Each domain and window length had one BH family for omnibus tests and one pooling all eligible contrasts. The observational rank-label permutation and log-power Welch, sex/age-adjusted HC3 and random mouse-intercept analyses of the previously selected endpoint are sensitivities. Percentile intervals use 2,000 mouse resamples per contrast. Leave-one-mouse-out bounds describe the range of effect estimates. MDE is an equal-variance, unadjusted two-sided t-model approximation at 80% power.

For raw LF, released dataset IDs and revisions, a monotonic AP sample-to-session transform, matching probe serials and physical contact maps were checked. LF count-to-voltage conversion uses per-channel SpikeGLX gains. Epoch selection subtracts wheel movements from feedback + 0.5 s to next stimulus − 0.5 s. Epochs are sampled deterministically within uninterrupted segments. Native and common-median-reference spectra use Hann periodograms and a full 2- or 4-s segment. The unit of PSD is µV²/Hz. Frequencies 55–65 Hz are linearly interpolated in log power only during the fixed FOOOF fit from 3–100 Hz. Peak reporting excludes peaks overlapping that interval. The adjusted power estimand is the signed integral above the fitted background. FOOOF output includes fit R² and error. One spectral bin spans 1/T Hz, and the lowest delta frequency has just two cycles at T = 2 s.

Burst envelopes use third-order zero-phase bandpass and Hilbert transforms on individual epochs, one low-frequency cycle trimmed from each edge, a within-insertion 75th-percentile threshold and at least three centre-frequency cycles. Eight cycles at the low edge are required before analysis. Morlet power is averaged across epochs after edge masking. PAC requires ≥10 sufficiently long epochs and uses 199 independently shifted amplitude surrogates. Coupling uses IBL QC-passing units, a separate field contact 100–400 µm away, PPC, cross-window PPC, matched-30-spike PLV and spike-count/LFP magnitude-squared coherence. Bipolar parcel connectivity is confined to simultaneous observations on one insertion. Imaginary coherence is signed in alphabetical parcel order.

## Results

Archived powers yielded 240 eligible omnibus and 1524 pairwise tests. 0 omnibus and 0 pairwise tests passed BH q < .05. MOs2/3 high gamma gave H = 11.599, p = 0.00889, q = 0.4996.

| a       | b       |   n_a |   n_b |   median_a |   median_b |   delta |   ci_low |   ci_high |         p |      q |
|:--------|:--------|------:|------:|-----------:|-----------:|--------:|---------:|----------:|----------:|-------:|
| WT      | Fmr1    |    10 |    10 |      48.4  |      73.79 |  0.32   |  -0.24   |    0.78   | 0.2413    | 0.9311 |
| WT      | Cntnap2 |    10 |     8 |      48.4  |     126.7  |  0.925  |   0.7    |    1      | 0.0003199 | 0.4876 |
| WT      | Shank3B |    10 |     7 |      48.4  |      86.69 |  0.6571 |   0.1429 |    1      | 0.02499   | 0.7415 |
| Fmr1    | Cntnap2 |    10 |     8 |      73.79 |     126.7  |  0.525  |   0      |    0.9    | 0.0676    | 0.8041 |
| Fmr1    | Shank3B |    10 |     7 |      73.79 |      86.69 |  0.3429 |  -0.2571 |    0.8286 | 0.2698    | 0.9393 |
| Cntnap2 | Shank3B |     8 |     7 |     126.7  |      86.69 | -0.1071 |  -0.75   |    0.5714 | 0.7789    | 1      |

The earlier four-family analysis was reproduced from the animal tables. Its Cntnap2–WT finding was significant in the original absolute subregional family. The expanded six-contrast family assigns it a different q-value.

## Figures

![MOs2/3 individual animals](../legacy/individual.png)

![Six effect sizes and pointwise intervals](../legacy/effects.png)

![Regional effects](../legacy/regional.png)

![Subregional effects](../legacy/subregional.png)

## Raw-signal coverage

364 insertions were scheduled in this run.

|   length | module        | status                |   insertions |
|---------:|:--------------|:----------------------|-------------:|
|        2 | acquisition   | complete              |          327 |
|        2 | acquisition   | failed                |           37 |
|        2 | connectivity  | complete              |          269 |
|        2 | connectivity  | no eligible endpoints |           58 |
|        2 | contamination | complete              |           38 |
|        2 | contamination | failed                |           19 |
|        2 | contamination | no eligible endpoints |          270 |
|        2 | coupling      | complete              |          276 |
|        2 | coupling      | failed                |           11 |
|        2 | coupling      | no eligible endpoints |           40 |
|        2 | dynamics      | complete              |          327 |
|        2 | spectral      | complete              |          327 |
|        4 | acquisition   | complete              |           15 |
|        4 | acquisition   | failed                |          349 |
|        4 | connectivity  | complete              |            2 |
|        4 | connectivity  | no eligible endpoints |           13 |
|        4 | contamination | complete              |            2 |
|        4 | contamination | no eligible endpoints |           13 |
|        4 | coupling      | complete              |            2 |
|        4 | coupling      | failed                |            1 |
|        4 | coupling      | no eligible endpoints |           12 |
|        4 | dynamics      | complete              |           15 |
|        4 | spectral      | complete              |           15 |

327 distinct insertions yielded raw LF. See module_flow.csv and the processing log for missingness and failed attempts.

Raw omnibus tests with sufficient coverage: 2876. Findings at within-domain BH q < .05: 3.

| domain           | region   | site   | metric                                 |     h |        p |   epsilon2 |   p_welch_log_sensitivity |        q |   family_tests |
|:-----------------|:---------|:-------|:---------------------------------------|------:|---------:|-----------:|--------------------------:|---------:|---------------:|
| contamination_2s | MOs      | MOs2/3 | native_absolute_uv2                    | 15.8  | 0.001243 |     0.5335 |                  0.002899 | 0.004973 |              4 |
| contamination_2s | MOs      | MOs2/3 | local_spike_interpolation_absolute_uv2 | 12.78 | 0.005133 |     0.4076 |                  0.00594  | 0.006844 |              4 |
| contamination_2s | MOs      | MOs2/3 | shifted_mask_control_absolute_uv2      | 12.78 | 0.005133 |     0.4076 |                  0.006491 | 0.006844 |              4 |

Raw pairwise tests with sufficient coverage: 18898. Findings at within-domain BH q < .05: 6.

| domain           | region   | site   | metric                                 | a    | b       |   n_a |   n_b |   median_a |   median_b |   delta |   ci_low |   ci_high |   loo_min |   loo_max |   d_mde80 |         p |        q |   family_tests |
|:-----------------|:---------|:-------|:---------------------------------------|:-----|:--------|------:|------:|-----------:|-----------:|--------:|---------:|----------:|----------:|----------:|----------:|----------:|---------:|---------------:|
| contamination_2s | MOs      | MOs2/3 | native_absolute_uv2                    | WT   | Cntnap2 |     7 |     8 |      18.15 |      119   |  1      |   1      |         1 |    1      |    1      |     1.569 | 0.0003108 | 0.007459 |             24 |
| contamination_2s | MOs      | MOs2/3 | local_spike_interpolation_absolute_uv2 | WT   | Cntnap2 |     7 |     8 |      54.82 |      159.9 |  0.8929 |   0.5714 |         1 |    0.875  |    1      |     1.569 | 0.002176  | 0.008702 |             24 |
| contamination_2s | MOs      | MOs2/3 | local_spike_interpolation_absolute_uv2 | Fmr1 | Cntnap2 |     8 |     8 |      41.02 |      159.9 |  0.875  |   0.625  |         1 |    0.8571 |    0.9286 |     1.507 | 0.001865  | 0.008702 |             24 |
| contamination_2s | MOs      | MOs2/3 | native_absolute_uv2                    | Fmr1 | Cntnap2 |     8 |     8 |      44.35 |      119   |  0.875  |   0.5312 |         1 |    0.8571 |    1      |     1.507 | 0.001865  | 0.008702 |             24 |
| contamination_2s | MOs      | MOs2/3 | shifted_mask_control_absolute_uv2      | WT   | Cntnap2 |     7 |     8 |      55.04 |      152.4 |  0.8929 |   0.5714 |         1 |    0.875  |    1      |     1.569 | 0.002176  | 0.008702 |             24 |
| contamination_2s | MOs      | MOs2/3 | shifted_mask_control_absolute_uv2      | Fmr1 | Cntnap2 |     8 |     8 |      41.45 |      152.4 |  0.875  |   0.625  |         1 |    0.8571 |    0.9286 |     1.507 | 0.001865  | 0.008702 |             24 |

**Raw MOs2/3 values from available insertions (µV²)**

| subject   | genotype   | pid                                  |   value |
|:----------|:-----------|:-------------------------------------|--------:|
| FMR012    | Fmr1       | 08ccd00c-0758-4614-9cc3-b0f87538bdb8 |  14.392 |
| FMR024    | Fmr1       | 11f6f999-a50a-4ae7-b39e-ddc25c4acc41 |  22.750 |
| NYU-31    | WT         | 1628d1c1-dca3-45c9-b71b-3e607f998e5c |  62.752 |
| NYU-41    | WT         | 1b7b6146-bac6-4070-b63f-9413b84f3c5e |  14.688 |
| FMR028    | Fmr1       | 1efd020c-d425-4091-a51f-19396f535efa |  45.840 |
| SH016     | Shank3B    | 25619adf-98d8-40d9-bd97-114717da6426 |  57.057 |
| NYU-42    | WT         | 339e7299-174c-4201-af8c-2846a271d419 |  56.153 |
| NYU-31    | WT         | 33e8ead6-fb11-4377-8e66-278525292343 |  11.797 |
| CSP025    | Cntnap2    | 39a08b8e-b3eb-446b-9ff7-b016b29ecd7a | 108.681 |
| FMR024    | Fmr1       | 40068e2e-9a32-41fc-b419-9896b16cd17c | 102.015 |
| FMR029    | Fmr1       | 426ebe0a-550c-4a64-8ffb-3fda878d5d52 | 136.304 |
| NYU-28    | WT         | 44cdb3db-e674-479b-8122-faac83215c1c |  12.113 |

**02165764-e0a1-46dd-a330-6c704774bb7b, 2-s epochs**

![bursts](../insertions/02165764-e0a1-46dd-a330-6c704774bb7b/2s/figures_3dcbfa42/bursts.png)

![connectivity](../insertions/02165764-e0a1-46dd-a330-6c704774bb7b/2s/figures_3dcbfa42/connectivity.png)

![phase](../insertions/02165764-e0a1-46dd-a330-6c704774bb7b/2s/figures_3dcbfa42/phase.png)

![spectrum](../insertions/02165764-e0a1-46dd-a330-6c704774bb7b/2s/figures_3dcbfa42/spectrum.png)

![wavelet](../insertions/02165764-e0a1-46dd-a330-6c704774bb7b/2s/figures_3dcbfa42/wavelet.png)

**041f272e-acae-47c1-9d33-f34147fd648b, 2-s epochs**

![bursts](../insertions/041f272e-acae-47c1-9d33-f34147fd648b/2s/figures_689bdfe5/bursts.png)

![phase](../insertions/041f272e-acae-47c1-9d33-f34147fd648b/2s/figures_689bdfe5/phase.png)

![spectrum](../insertions/041f272e-acae-47c1-9d33-f34147fd648b/2s/figures_689bdfe5/spectrum.png)

![wavelet](../insertions/041f272e-acae-47c1-9d33-f34147fd648b/2s/figures_689bdfe5/wavelet.png)

**044e3d53-8f5b-4532-8d82-ddd78b126a60, 2-s epochs**

![bursts](../insertions/044e3d53-8f5b-4532-8d82-ddd78b126a60/2s/figures_649efd12/bursts.png)

![connectivity](../insertions/044e3d53-8f5b-4532-8d82-ddd78b126a60/2s/figures_649efd12/connectivity.png)

![spectrum](../insertions/044e3d53-8f5b-4532-8d82-ddd78b126a60/2s/figures_649efd12/spectrum.png)

![wavelet](../insertions/044e3d53-8f5b-4532-8d82-ddd78b126a60/2s/figures_649efd12/wavelet.png)

**044e3d53-8f5b-4532-8d82-ddd78b126a60, 4-s epochs**

![bursts](../insertions/044e3d53-8f5b-4532-8d82-ddd78b126a60/4s/figures_7705bbe3/bursts.png)

![spectrum](../insertions/044e3d53-8f5b-4532-8d82-ddd78b126a60/4s/figures_7705bbe3/spectrum.png)

![wavelet](../insertions/044e3d53-8f5b-4532-8d82-ddd78b126a60/4s/figures_7705bbe3/wavelet.png)

**04a449bc-547a-4989-93fe-d6605cfa5206, 2-s epochs**

![bursts](../insertions/04a449bc-547a-4989-93fe-d6605cfa5206/2s/figures_5fbe0446/bursts.png)

![connectivity](../insertions/04a449bc-547a-4989-93fe-d6605cfa5206/2s/figures_5fbe0446/connectivity.png)

![phase](../insertions/04a449bc-547a-4989-93fe-d6605cfa5206/2s/figures_5fbe0446/phase.png)

![spectrum](../insertions/04a449bc-547a-4989-93fe-d6605cfa5206/2s/figures_5fbe0446/spectrum.png)

![wavelet](../insertions/04a449bc-547a-4989-93fe-d6605cfa5206/2s/figures_5fbe0446/wavelet.png)

**04fafabb-d237-4ce8-a738-68f98362e64d, 2-s epochs**

![bursts](../insertions/04fafabb-d237-4ce8-a738-68f98362e64d/2s/figures_c908a1fe/bursts.png)

![connectivity](../insertions/04fafabb-d237-4ce8-a738-68f98362e64d/2s/figures_c908a1fe/connectivity.png)

![phase](../insertions/04fafabb-d237-4ce8-a738-68f98362e64d/2s/figures_c908a1fe/phase.png)

![spectrum](../insertions/04fafabb-d237-4ce8-a738-68f98362e64d/2s/figures_c908a1fe/spectrum.png)

![wavelet](../insertions/04fafabb-d237-4ce8-a738-68f98362e64d/2s/figures_c908a1fe/wavelet.png)

**05549272-e867-4a2b-9e8b-fad0bca8c504, 2-s epochs**

![bursts](../insertions/05549272-e867-4a2b-9e8b-fad0bca8c504/2s/figures_74ee22ee/bursts.png)

![connectivity](../insertions/05549272-e867-4a2b-9e8b-fad0bca8c504/2s/figures_74ee22ee/connectivity.png)

![phase](../insertions/05549272-e867-4a2b-9e8b-fad0bca8c504/2s/figures_74ee22ee/phase.png)

![spectrum](../insertions/05549272-e867-4a2b-9e8b-fad0bca8c504/2s/figures_74ee22ee/spectrum.png)

![wavelet](../insertions/05549272-e867-4a2b-9e8b-fad0bca8c504/2s/figures_74ee22ee/wavelet.png)

**057d659a-c648-4bd7-9eb5-e9e28330d148, 2-s epochs**

![bursts](../insertions/057d659a-c648-4bd7-9eb5-e9e28330d148/2s/figures_1787804c/bursts.png)

![connectivity](../insertions/057d659a-c648-4bd7-9eb5-e9e28330d148/2s/figures_1787804c/connectivity.png)

![phase](../insertions/057d659a-c648-4bd7-9eb5-e9e28330d148/2s/figures_1787804c/phase.png)

![spectrum](../insertions/057d659a-c648-4bd7-9eb5-e9e28330d148/2s/figures_1787804c/spectrum.png)

![wavelet](../insertions/057d659a-c648-4bd7-9eb5-e9e28330d148/2s/figures_1787804c/wavelet.png)

## Discussion

A larger absolute high-frequency signal in superficial secondary motor cortex can reflect local spiking, aperiodic amplitude or slope, the reference, recording depth, or oscillatory activity. Independent windows, local reference sensitivity, between-window phase consistency and spike interpolation with a time-shifted sham address different parts of that ambiguity. Neither the archive nor a small raw pilot determines which mechanism explains a group difference.

## Limitations

Selected-endpoint analyses reuse the discovery mice. Pointwise intervals and nominal p-values are unadjusted. Cross-domain searches add multiplicity beyond domain-specific BH. A stationary wheel does not establish sleep, arousal or freedom from facial motion. The release flags upper-channel headstage problems. Relative RMS screening can miss broadband noise of plausible amplitude. Short epochs limit low-frequency burst, PAC and connectivity estimates. Sparse anatomy, genotype-by-age imbalance and uncertain individual zygosity limit causal inference. Local spike interpolation is a diagnostic on band-limited LF and cannot remove unsorted spikes or all distant sources. Cross-probe connectivity is outside the implemented estimator.

## Conclusions

The archived MOs2/3 contrast has a large effect estimate and strong rank separation. Its significance depends on the specified family of hypotheses. A cohort-level mechanistic claim requires sufficient raw-data coverage and independent replication.

## Data and methods references

Noel et al., A common computational and neural anomaly across mouse models of autism. IBL release 2025_Q3_Noel_et_al_Autism, doi:10.6084/m9.figshare.30024880. Donoghue et al., doi:10.1038/s41593-020-00744-x. Vinck et al., doi:10.1016/j.neuroimage.2010.01.073. Vinck et al., doi:10.1016/j.neuroimage.2011.01.055.
