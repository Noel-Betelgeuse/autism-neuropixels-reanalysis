from pathlib import Path
import os
import pandas as pd


def write_report(out,hist,flow,planned,scope):
    parts=['# Intertrial wheel-still LFP in four Angelaki mouse lines',
           '## Abstract',f'This {scope} run analyzed released IBL recordings and archived insertion summaries. The independent unit for genotype inference was the mouse. The MOs2/3 endpoint was selected in the earlier analysis and is exploratory in this cohort.',
           '## Methods',
           'Legacy power was reconstructed as the median of insertion estimates within mouse. Identical region/subregion hypotheses were removed after comparing insertion identities, contact counts and values. Subject line and sex came from the public Alyx subject records. An unknown line was excluded from new genotype inference. A line documents cohort assignment and does not establish individual zygosity.',
           'Four-group Kruskal–Wallis and six two-sided Mann–Whitney contrasts required at least five independent mice in each participating group. Each domain and window length had one BH family for omnibus tests and one pooling all eligible contrasts. The observational rank-label permutation and log-power Welch, sex/age-adjusted HC3 and random mouse-intercept analyses of the previously selected endpoint are sensitivities. Percentile intervals use 2,000 mouse resamples per contrast. Leave-one-mouse-out bounds describe the range of effect estimates. MDE is an equal-variance, unadjusted two-sided t-model approximation at 80% power.',
           'For raw LF, released dataset IDs and revisions, a monotonic AP sample-to-session transform, matching probe serials and physical contact maps were checked. LF count-to-voltage conversion uses per-channel SpikeGLX gains. Epoch selection subtracts wheel movements from feedback + 0.5 s to next stimulus − 0.5 s. Epochs are sampled deterministically within uninterrupted segments. Native and common-median-reference spectra use Hann periodograms and a full 2- or 4-s segment. The unit of PSD is µV²/Hz. Frequencies 55–65 Hz are linearly interpolated in log power only during the fixed FOOOF fit from 3–100 Hz. Peak reporting excludes peaks overlapping that interval. The adjusted power estimand is the signed integral above the fitted background. FOOOF output includes fit R² and error. One spectral bin spans 1/T Hz, and the lowest delta frequency has just two cycles at T = 2 s.',
           'Burst envelopes use third-order zero-phase bandpass and Hilbert transforms on individual epochs, one low-frequency cycle trimmed from each edge, a within-insertion 75th-percentile threshold and at least three centre-frequency cycles. Eight cycles at the low edge are required before analysis. Morlet power is averaged across epochs after edge masking. PAC requires ≥10 sufficiently long epochs and uses 199 independently shifted amplitude surrogates. Coupling uses IBL QC-passing units, a separate field contact 100–400 µm away, PPC, cross-window PPC, matched-30-spike PLV and spike-count/LFP magnitude-squared coherence. Bipolar parcel connectivity is confined to simultaneous observations on one insertion. Imaginary coherence is signed in alphabetical parcel order.',
           '## Results']
    if hist:
        o=pd.read_csv(hist/'omnibus.csv');p=pd.read_csv(hist/'pairwise.csv')
        sel=(p.site=='MOs2/3')&(p.metric=='High gamma_absolute_uv2');s=p[sel]
        omnibus=o[(o.site=='MOs2/3')&(o.metric=='High gamma_absolute_uv2')].iloc[0]
        parts+= [f'Archived powers yielded {len(o)} eligible omnibus and {len(p)} pairwise tests. {sum(o.q<.05)} omnibus and {sum(p.q<.05)} pairwise tests passed BH q < .05. MOs2/3 high gamma gave H = {omnibus.h:.3f}, p = {omnibus.p:.5f}, q = {omnibus.q:.4f}.',
                 s[['a','b','n_a','n_b','median_a','median_b','delta','ci_low','ci_high','p','q']].to_markdown(index=False,floatfmt='.4g'),
                 'The earlier four-family analysis was reproduced from the animal tables. Its Cntnap2–WT finding was significant in the original absolute subregional family. The expanded six-contrast family assigns it a different q-value.',
                 '## Figures']
        for name,title in [('individual','MOs2/3 individual animals'),('effects','Six effect sizes and pointwise intervals'),('regional','Regional effects'),('subregional','Subregional effects')]:
            parts.append(f'![{title}]({os.path.relpath(hist/(name+".png"),out)})')
    if len(flow):
        parts.extend(['## Raw-signal coverage',f'{len(planned)} insertions were scheduled in this run.',
                     flow.groupby(['length','module','status']).size().rename('insertions').reset_index().to_markdown(index=False)])
        ac=flow[flow.module.eq('acquisition') & flow.n_windows.gt(0)]
        parts.append(f'{ac.pid.nunique()} distinct insertions yielded raw LF. See module_flow.csv and the processing log for missingness and failed attempts.')
        for tab in ['omnibus','pairwise']:
            try:d=pd.read_csv(out/(tab+'.csv'))
            except (FileNotFoundError,pd.errors.EmptyDataError):continue
            if len(d):
                parts.append(f'Raw {tab} tests with sufficient coverage: {len(d)}. Findings at within-domain BH q < .05: {sum(d.q<.05)}.')
                if (d.q<.05).any(): parts.append(d[d.q<.05].nsmallest(20,'q').to_markdown(index=False,floatfmt='.4g'))
        if (out/'insertion_metrics.csv.gz').exists():
            im=pd.read_csv(out/'insertion_metrics.csv.gz')
            s=im[(im.domain=='spectrum_2s')&(im.site=='MOs2/3')&(im.metric=='High gamma_absolute_uv2')]
            if len(s):parts.extend(['**Raw MOs2/3 values from available insertions (µV²)**',s[['subject','genotype','pid','value']].head(12).to_markdown(index=False,floatfmt='.3f')])
        for _,r in ac.head(8).iterrows():
            parent=out.parent/'insertions'/r.pid/f'{r.length:g}s'
            plots=sorted(parent.glob('figures_*/*.png'))
            if plots:
                parts.append(f'**{r.pid}, {r.length:g}-s epochs**')
                for fig in plots:parts.append(f'![{fig.stem}]({os.path.relpath(fig,out)})')
    parts+=['## Discussion','A larger absolute high-frequency signal in superficial secondary motor cortex can reflect local spiking, aperiodic amplitude or slope, the reference, recording depth, or oscillatory activity. Independent windows, local reference sensitivity, between-window phase consistency and spike interpolation with a time-shifted sham address different parts of that ambiguity. Neither the archive nor a small raw pilot determines which mechanism explains a group difference.',
            '## Limitations','Selected-endpoint analyses reuse the discovery mice. Pointwise intervals and nominal p-values are unadjusted. Cross-domain searches add multiplicity beyond domain-specific BH. A stationary wheel does not establish sleep, arousal or freedom from facial motion. The release flags upper-channel headstage problems. Relative RMS screening can miss broadband noise of plausible amplitude. Short epochs limit low-frequency burst, PAC and connectivity estimates. Sparse anatomy, genotype-by-age imbalance and uncertain individual zygosity limit causal inference. Local spike interpolation is a diagnostic on band-limited LF and cannot remove unsorted spikes or all distant sources. Cross-probe connectivity is outside the implemented estimator.',
            '## Conclusions','The archived MOs2/3 contrast has a large effect estimate and strong rank separation. Its significance depends on the specified family of hypotheses. A cohort-level mechanistic claim requires sufficient raw-data coverage and independent replication.',
            '## Data and methods references','Noel et al., A common computational and neural anomaly across mouse models of autism. IBL release 2025_Q3_Noel_et_al_Autism, doi:10.6084/m9.figshare.30024880. Donoghue et al., doi:10.1038/s41593-020-00744-x. Vinck et al., doi:10.1016/j.neuroimage.2010.01.073. Vinck et al., doi:10.1016/j.neuroimage.2011.01.055.']
    (out/'REPORT.md').write_text('\n\n'.join(parts)+'\n')
