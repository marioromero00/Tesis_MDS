# Borrador Paper 16-12-2026

> [!info] Estado
> First full draft of a journal paper derived from the master's thesis, written on 16-12-2026 from: `documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md` (main source, cited below as "RD"), `Borrador Conclusiones 23-11-2026.md`, `Borrador Secciones pendientes 23-11-2026.md` (cited as "SP"), `repos/Tesis_MDS/documentacion/Cierre_Experimental_Final_23-11-2026.md`, `repos/Tesis_MDS/resultados/modelos_temporales_41p_14-12-2026/INFORME.md` and `AUDITORIA_RESULTADOS.md`, and the minuta of 23-11-2026. No new analysis was run. Numbers are copied from those sources; decimal commas were converted to decimal points and thousands separators to commas, without re-rounding. Each results paragraph ends with an HTML comment naming its source. **There is no recorded approval of the thesis supervisor** for these results, their framing, the 0.02 margin or any of the seven open decisions of the minuta; this draft uses them provisionally. Two subsections (S1, S2) are placeholders for analyses not yet available. Notes for the author, in Spanish, are at the end.

---

## Title

**Disjoint-signal pseudo-labels for attention and arousal from multimodal physiology: recent history helps modestly, sequence models do not, and signal disjointness is not physiological independence**

*Alternative (shorter):* What a student model learns from a teacher built on other signals: pseudo-labelled attention and arousal from EEG, GSR, eye tracking and pupillometry

**Authors:** [PENDIENTE: authors, affiliations, corresponding author]

## Abstract

Physiological detection of attention and arousal usually lacks ground truth. We examined a pseudo-labelling protocol in which a fixed labelling rule (the teacher) derives labels from one set of signals and a student model predicts them from a disjoint set. Forty-one participants viewed a session of on-screen stimuli (websites, texts, designs and images) while EEG, galvanic skin response (GSR), eye tracking and pupillometry were recorded. An attention pseudo-label built from ocular behaviour was predicted from EEG and GSR; an arousal pseudo-label built from GSR was predicted from EEG, gaze and pupil. Two-second windows were evaluated with person-grouped cross-validation, per-person AUC, person bootstrap, sign-flip tests, Holm correction and decision rules with a 0.02 AUC margin. EEG detected the attention pseudo-label in all participants (AUC 0.681), but removing three ocular independent components lowered it to 0.621: about a third of the above-chance detection (0.060 of 0.181) depends on ocular components (a lower bound, not a demonstration). Recent-history summaries improved attention detection (+0.029 [+0.021; +0.037]), but elapsed time within the stimulus reproduced the gain. For arousal, history excluding the label windows exceeded a placebo history (+0.046 [+0.018; +0.073]) in an analysis specified after seeing the placebo result. LSTM, BiLSTM, TCN and Transformer models given the ordered history were inferior to a static gradient-boosting model given its summary for attention, and inconclusive for arousal. Arousal was not detectable from the current window. All analyses reuse the same, previously consulted participants. Disjoint signals avoid circularity by construction but do not ensure physiological independence.

<!-- Recuento aproximado del resumen: ~250 palabras. fuente: RD §6.1, §7.1, §7.3, §7.9, §7.11; repos/Tesis_MDS/resultados/modelos_temporales_41p_14-12-2026/INFORME.md -->

**Keywords:** pseudo-labels; multimodal physiological signals; EEG; electrodermal activity; eye tracking; attention; arousal; ocular artefacts; temporal models; person-grouped cross-validation

---

## 1. Introduction

Detecting attention and arousal from physiological signals is attractive for human–computer interaction because the signals are continuous and do not interrupt the user. The obstacle is the label. Questionnaires are coarse in time, and there is rarely an external, window-by-window measure of whether a person attended to what was on screen or how activated they were. A common workaround is to derive labels from some of the recorded signals and train models on others [CITA PENDIENTE: pseudo-labelling / weak supervision in affective computing; co-training and multi-view learning]. The danger of that workaround is circularity: if the signal that defines the label is also an input to the model, good performance only shows that the model reconstructs the labelling rule.

This paper reports a study built around a simple guard against circularity. For each target, a fixed labelling rule — here called the teacher (*Modelo Profesor*) — computes a pseudo-label from one set of signals, and a student model (*Modelo Estudiante*) predicts that label from a disjoint set. Attention is labelled from ocular behaviour (eye tracking and pupillometry) and predicted from EEG and GSR; arousal (activation) is labelled from GSR and predicted from EEG, eye tracking and pupillometry. The teacher is a fixed rule (a principal component or a standardised average), not a trained network whose knowledge is transferred; the setup is not knowledge distillation.

The study was designed to test whether temporal multimodal models outperform comparable static models out of sample. Its most useful results, however, concern what such a protocol can and cannot show. We make four contributions, each with its limits stated alongside it:

1. **A pseudo-labelling protocol with disjoint signals, and evidence of its limit.** Disjoint signals avoid circularity by definition, but not physiological independence. The EEG carries an electrical copy of ocular behaviour: about a third of the EEG-based detection of the ocular attention pseudo-label above chance (0.060 of 0.181 AUC) depends on ocular independent components. We treat this as a lower bound on the ocular contribution, not as a demonstration that the rest is cerebral or ocular.
2. **Recent signal history improves pseudo-label detection modestly, and the origin of the gain must be controlled.** In attention, the whole gain is reproduced by a single number, elapsed time within the stimulus. In arousal, a history that excludes the label's averaging windows exceeds a placebo history; this contrast was specified after seeing the placebo result, and the placebo does not equalise the stimulus.
3. **Sequence architectures do not outperform a static model given a summary of the same history.** GRU, LSTM, BiLSTM, TCN and Transformer models were not better than gradient boosting with history summary statistics; in attention the four registered architectures were inferior.
4. **The arousal pseudo-label, dominated by the tonic GSR level, was not detectable from the other signals in the current window**, and only weakly with history.

We distinguish throughout between what is *observed* (the eyes are on the stimulus) and what is *attended*. The models predict pseudo-labels, not ground-truth attention, and "arousal" or "activation" refers to the GSR-derived score, not to emotion in a broad sense. All analyses after the change to a 41-person cross-validated design were protocol-registered before obtaining predictions, but they were directed by earlier results and reuse participants already consulted; none is an independent confirmation.

## 2. Related work

**Ocular artefacts in the EEG.** The eye behaves as an electrical dipole, with the cornea positive relative to the retina, so every eye rotation changes the potential recorded at nearby electrodes (Croft & Barry, 2000; Plöchl, Ossandón & König, 2012). Blinks add a large deflection with a frontopolar maximum (Iwasaki et al., 2005), attributed mainly to the eyelid sliding over the cornea (Plöchl et al., 2012). A third source is the saccadic spike potential, a brief broadband discharge at saccade onset attributed to the extraocular muscles, which contaminates high EEG frequencies (Yuval-Greenberg et al., 2008; Keren, Yuval-Greenberg & Deouell, 2010; Hipp & Siegel, 2013). Activity of frontal and temporal muscles can also mask or mimic beta and alpha rhythms (Goncharova et al., 2003).

**Removing ocular activity.** Independent component analysis (ICA) was proposed to separate and remove such artefacts (Jung et al., 2000); it separates at most as many sources as channels. Under free viewing, ICA with common settings can leave residual artefact or remove brain activity, depending on filtering and on the data used for fitting (Dimigen, 2020). Co-registration of eye movements and EEG also shows fixation-related brain responses, such as the occipital lambda response after each saccade, which are cerebral but timed by eye movements (Dimigen et al., 2011). These works imply that EEG features and ocular behaviour are coupled through several routes, which matters whenever an ocular label is predicted from EEG.

**Attention-related EEG.** Alpha-band power has been related to attention and to the inhibition of task-irrelevant regions (Klimesch, 2012), the most plausible cerebral correlate of attention among the candidates considered here. Compact convolutional networks such as EEGNet learn temporal and spatial filters directly from the raw EEG (Lawhern et al., 2018). [CITA PENDIENTE: EEG-based attention detection in HCI / web or screen tasks; multimodal attention detection with eye tracking and EEG.]

**Electrodermal activity and pupil.** Skin conductance reflects sweat-gland activity, innervated exclusively by the sympathetic nervous system (Benedek & Kaernbach, 2010). Its central regulation involves brain regions implicated in emotion, attention and cognition (Critchley, 2002). A conductance response is attributed to an event when it starts typically 1–3 s or 1–5 s after it; responses rise quickly, decay slowly and overlap (Benedek & Kaernbach, 2010). At rest, higher skin-conductance level accompanies lower global alpha power, a tonic relation observed between conditions (caffeine vs placebo; eyes open vs closed) (Barry et al., 2005, 2007). Pupil diameter responds to light, near focus and arousal or mental effort (Mathôt, 2018). [CITA PENDIENTE: arousal detection from EDA/EEG in affective computing; dimensional models of affect.]

**Temporal and multimodal models.** [CITA PENDIENTE: recurrent networks (GRU, LSTM, BiLSTM), temporal convolutional networks and Transformers for physiological time series; early/intermediate/late fusion in multimodal affect recognition; gradient-boosted trees as strong tabular baselines.] We are not aware of verified prior work that tests the gain of temporal models against (i) a placebo history from the same person and (ii) elapsed time in the stimulus; [CITA PENDIENTE: check literature before claiming novelty].

**Evaluation.** [CITA PENDIENTE: subject-independent / leave-subjects-out evaluation in physiological ML; person-level inference; percentile bootstrap; Holm correction; equivalence testing with a practical margin.]

## 3. Methods

### 3.1 Participants and session

The dataset (sample collection 2 of the project [PENDIENTE: confirm name and funding wording]) contains 48 participants (P1–P48), each with one main session, recorded between 8 and 30 August 2025. Participants belonged to one of four experimental groups (13, 12, 12 and 11 people); in the data each group corresponds to a presentation order of the stimuli. Seven participants were set aside with criteria fixed before any model was trained: four for unusable EEG (saturation or flat repetition above 30%), two because the export contained no GSR, and one (P29) whose EEG started 329.9 s before the eye tracker, kept only for sensitivity analyses. No participant was excluded on the basis of model performance. The main analysis therefore uses 41 participants. [PENDIENTE: recruitment, inclusion criteria, age, sex, informed consent, ethics committee approval, criterion used to form the four groups, task and instructions — this information is not in the thesis notes and must be obtained from the project.]

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Secciones pendientes 23-11-2026.md §4.3 -->

**Stimuli.** The session is not purely web browsing. Stimulus names in the export define seven categories (Table 1). Websites account for 29% of the windows with an attention label and 46% of those with an arousal label; the rest are texts, designs, numbered stimuli, images labelled `emotion` or `blur`, and instructions. The content and purpose of numbered stimuli and of `emotion`/`blur` images, the task and the instructions are not documented in the available notes, and categories are assigned by name, not content.

**Table 1.** Stimulus categories and labelled windows.

| Category | Windows with attention label | Windows with arousal label |
|---|---:|---:|
| Websites (five) | 6,423 (29%) | 5,457 (46%) |
| Stimuli identified only by a number | 6,637 | 3,291 |
| Designs | 4,082 | 1,316 |
| Texts | 2,255 | 1,285 |
| Images labelled `emotion` | 1,792 | 401 |
| Images labelled `blur` | 891 | 0 |
| Instructions | 96 | 46 |
| Total | 22,176 | 11,796 |

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §6.3; repos/Tesis_MDS/resultados/ampliacion_41p_16-11-2026/por_categoria.csv -->

### 3.2 Signals and synchronisation

Eye tracking, pupillometry and GSR were exported from Tobii Pro Lab (version 1.241.54542; screen 1920 × 1080 px) in one file sharing a clock. EEG was recorded with an OpenBCI Cyton board with Daisy module (16 channels at 125 Hz) in separate files. Native rates were kept (about 125 Hz EEG, 60 Hz gaze and pupil, 15 Hz GSR). There were no shared hardware triggers. Both systems were aligned by absolute clock (UTC); clock drift could not be estimated. A post hoc check comparing EEG with gaze and blinks found the EEG lagging the eye tracker by 0.18–0.53 s in the 41 participants (median 0.45 s), i.e. EEG windows are shifted by 9%–26% (median 22%) of their length relative to the other signals. The offset clusters around two values (about 0.28 s and 0.48 s), suggesting a systematic acquisition cause that was not investigated. It was not corrected because windows were frozen; its effect was not measured. The EEG reference, ground, electrode type and impedances, the eye-tracker model, viewing distance, GSR device and site, and room lighting and temperature are not documented. The electrode montage was not documented either; blink and gaze artefact topography is compatible with the device's default montage (blink response about 150 µV at the two frontopolar channels, decreasing to 18–29 µV at central, temporal, parietal and occipital channels; horizontal gaze entering with opposite sign at the two lateral frontal channels in 31 of 37 participants with both channels usable).

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Secciones pendientes 23-11-2026.md §4.6.1, §4.7; Borrador Resultados y Discusión 23-11-2026.md §7.8; repos/Tesis_MDS/resultados/montaje_ocular_41p_23-11-2026/INFORME.md -->

### 3.3 Preprocessing and windows

**GSR** was standardised per session; a second-order Butterworth low-pass filter at 0.05 Hz, applied forward and backward, gave the tonic component, and the phasic component was the residual. Skin-conductance responses (SCR) were counted as local maxima of the phasic component within each window (minimum prominence 0.05 standardised units); this count was not validated against a reference method. The physical unit of GSR is not declared in the export. **Eye tracking** used Tobii's I-VT classification as exported; fixation durations summed in a window are those of complete events, even if they extend beyond the window. **Pupil** diameter combined valid samples of both eyes, with linear interpolation of short gaps, per-session standardisation and no luminance correction. **EEG** was analysed with the acquisition reference, without re-referencing or amplitude-based rejection; per channel and window, the linear trend was removed, a 50 Hz notch and a 1–45 Hz fourth-order Butterworth band-pass were applied, and Welch spectra (1-s segments) were computed. Per-channel features (log and relative band power in five bands, entropy, spectral moments, Hjorth parameters, amplitude and quality indicators) plus six window-level features gave 342 EEG variables, to which nine variables of a 16-channel summary were added (351 in total). EEG quality as a record of brain activity was therefore not established.

The unit of analysis is a 2-s window with a 1-s step, defined within each continuous presentation of a stimulus (segment); no window crosses a stimulus change. The 41 participants contribute 22,211 windows. Segments are short (median of three windows in attention).

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Secciones pendientes 23-11-2026.md §4.6.3–§4.6.5, §4.7, §4.8.2; Borrador Resultados y Discusión 23-11-2026.md §6.3 -->

### 3.4 Teacher rules, student inputs and pseudo-labels

**Table 2.** Disjoint signal assignment (non-circularity rule).

| Target | Signals that build the label (teacher) | Signals that predict it (student) | Student input variables |
|---|---|---|---|
| Attention | Eye tracking and pupillometry | EEG and GSR | 360 (351 EEG, 9 GSR) |
| Arousal (activation) | GSR | EEG, eye tracking and pupillometry | 367 (351 EEG, 10 eye tracking, 6 pupil) |

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Secciones pendientes 23-11-2026.md §4.7; repos/Tesis_MDS/resultados/modelos_temporales_41p_14-12-2026/AUDITORIA_RESULTADOS.md §2 -->

**Attention Score.** The teacher is the first principal component of five gaze and pupil variables (total and mean fixation duration, gaze dispersion, gaze path length, normalised pupil), fitted on the 25 training participants of the original split; it explains 51.5% of their variance. Dispersion and path length enter inverted. In practice the label is gaze behaviour: loadings are 0.557 (path length), 0.520 (dispersion), 0.508 (mean fixation duration) and 0.398 (total fixation time), while the pupil barely weighs and with opposite sign (−0.052). A window is "high" if its score exceeds the person's session median; 22,176 windows of the 41 participants are labelled. "High" thus designates a quieter gaze (longer fixations, less dispersion and path than usual for that person). It does not designate greater attention in any validated sense, and its direction is a design label, not an established direction of the construct. Because complete fixation durations are summed, the fixation total exceeds 2,000 ms in about 28% of labelled windows and 3,000 ms in 4%, so the label's temporal support exceeds 2 s. An equal-weight version of the teacher, proposed in the design notes as primary, agrees with the PCA version in 66% of training windows (Cohen's kappa 0.33); the analyses continued with the PCA version after observing in training that models predicted it better — a criterion that does not make a label more valid and may favour the version most tied to eye movements. Which version defines the score is an open decision. A position-corrected attention label (median within position bins of the stimulus instead of over the session) was also built as an analysis; it agrees with the original in 90.6% of windows (per-person kappa 0.81).

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §6.1 -->

**Arousal Score.** Four GSR components per window (mean tonic level, mean phasic component, number of SCR and their mean prominence; the last two log(1+x)-transformed) are standardised within person, averaged, re-standardised, and then averaged over five consecutive valid windows (6 s of signal) and standardised again. A window is "high" if its 6-s score exceeds the person's median; ties are left unlabelled. This version (GSR V2) corrects an index-alignment error of an earlier version and requires at least 50% GSR coverage. It keeps 11,796 of 22,211 windows, mostly losing windows that lack five consecutive valid windows within the same stimulus. In practice the score is the slow (<0.05 Hz), session-relative GSR component, here called tonic level, which includes the accumulation of slow response tails: within person, the window's tonic level orders the label with AUC 0.911, against 0.595 for the phasic component and 0.522 for SCR count and prominence (in the 32 participants in which these vary; 0.518 with all 41) (descriptive, not registered). Because the tonic filter is bidirectional over the whole session, only 49% of the GSR weight on the tonic part of a window's label falls within its nominal support [t−4, t+2) s; 25% falls before t−4 and 25% after t+2. The label of a window thus includes GSR from several seconds later. This is not leakage — GSR is not an input of the arousal student — but it changes what the history contrasts can show (Section 5).

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §6.1; Borrador Secciones pendientes 23-11-2026.md §4.5.2 -->

Both pseudo-labels are binary, relative to each person's session, computed offline with normalisation over the full session (including evaluated persons), and not validated against any external measure. The attention label rests on what is observed as a proxy for what is attended, without validating it.

### 3.5 Representations and models

**Current window vs history.** Each model is compared with and without a summary of the recent history: the mean and standard deviation of each variable over previous windows of the same segment, up to 32 windows, including the current one. History restarts at a stimulus change or a gap and uses all valid windows, labelled or not. Because stimuli are short, the effective history is much shorter than 32: in attention, median 5 and mean 7.8 windows, with 0.8% of labelled rows reaching 32 and 53% having 5 or fewer; in arousal, median 9, mean 12.6, 1.6% with 32. The number of windows in the summary implicitly informs the model of the window's position within the stimulus.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §6.2; repos/Tesis_MDS/resultados/modelos_temporales_41p_14-12-2026/INFORME.md (Límites); AUDITORIA_RESULTADOS.md hallazgo 1 -->

**Model families.** (i) HistGradientBoosting (HGB) [CITA PENDIENTE: scikit-learn / gradient boosting], with the number of leaves chosen in internal validation on the 25 training participants (7 for attention, 15 for arousal). (ii) Sequence models receiving the ordered history (up to 32 windows) of the same per-window variables: a GRU (evaluated on 16-11 and again on 14-12) and, in a registered stage of 14-12-2026, LSTM, BiLSTM, TCN and Transformer [CITA PENDIENTE: each architecture]. All networks share one fixed configuration inherited from the GRU, without hyperparameter search or early stopping; three seeds per network are trained and their probabilities averaged All networks project each window with a linear layer to 64 units (ReLU), apply the temporal body and read out at the last valid (current) window through dropout 0.3 and a linear layer; they are trained with AdamW (learning rate 0.001, weight decay 0.01), batch 256, 12 epochs and a person- and class-balanced weighted binary cross-entropy. Bodies: GRU and LSTM, one layer of 64 units; BiLSTM, one layer of 32 units per direction; TCN, four residual causal blocks, kernel 3, dilations 1/2/4/8, 64 channels; Transformer, two encoder layers, model width 64, four heads, feed-forward width 128, learned positional embeddings. <!-- fuente: repos/Tesis_MDS/resultados/modelos_temporales_41p_14-12-2026/protocolo.json -->. Causality was enforced: the BiLSTM's backward pass starts at the current window, the TCN uses left-padded causal convolutions (receptive field 61 windows), and the Transformer uses causal and padding masks; altering padding positions does not change the output. (iii) Multilayer perceptrons (MLP) for a secondary comparison of early, intermediate and late fusion. (iv) A compact EEGNet-type convolutional network (1,217 parameters; Lawhern et al., 2018) on the 16-channel, 2-s EEG, filtered as for feature extraction, scaled per person and channel with the whole session and clipped to ±8 units; one architecture fixed in advance, no search.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §6.2; repos/Tesis_MDS/resultados/modelos_temporales_41p_14-12-2026/INFORME.md; AUDITORIA_RESULTADOS.md §2–§3 -->

**Controls for the origin of a history gain.** (a) *Placebo history*: the same number of windows from the same person, drawn at random from other stimuli, earlier or later; it equalises person and history length but not stimulus or proximity in the session. (b) *Position*: seconds elapsed since segment onset, as the only added variable. (c) *Shifted history*: history excluding the six most recent windows, so that it does not overlap the five windows averaged by the Arousal Score (it still overlaps the tonic filter's support); these models also received an undeclared column with the number of shifted windows. (d) *Temporal curve*: current window plus mean and SD of windows starting L to L+6 s earlier (L = 6, 12, 24, 48, 96 s), regardless of stimulus, against a same-person placebo at ≥150 s, either as scattered windows or as a contiguous block. (e) *Stratified AUC*: per-person AUC computed only over pairs of windows from the same stimulus, the same session minute or the same position.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §6.2 -->

**Ocular cleaning of the EEG.** Per person, FastICA [CITA PENDIENTE: FastICA] was fitted on the whole session filtered at 1–45 Hz, with as many components as usable channels (11–16), excluding samples within 1 s of saturation. Each component received an ocular score: its maximum correlation, in 1–15 Hz, with horizontal gaze, vertical gaze or blinks from the eye tracker (blink: 50–500 ms with both eyes invalid, which includes tracking losses). The three highest-scoring components were removed regardless of score (no threshold). As a control, the three highest-variance components outside the four most ocular ones were removed.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §6.2, §7.9; Borrador Secciones pendientes 23-11-2026.md §4.6.4 -->

### 3.6 Evaluation design

The configuration was chosen only with the 25 training participants of an original person split (25 training, 8 validation, 8 test, stratified by experimental group) and then frozen. The number of leaves was chosen by the mean internal-validation AUC of models with 1, 8 and 32 windows of context, so the criterion includes the history model. An evaluation on the original split (here "V3 closure") showed no consistent advantage of the history model for either target. After that result, and because the validation and test participants had already been consulted more than once, the main analysis was redesigned as person-grouped cross-validation over the 41 participants (8 groups), so that no person is in both fitting and evaluation. This is a post-data design change and all subsequent results must be read accordingly. From 22-11-2026, cross-validation was repeated over 5 new partitions and each person's AUC averaged over them; the temporal curve and some checks used one partition. Imputation and scaling were fitted on training persons of each fold only; pseudo-labels, GSR and pupil standardisation, and the bidirectional tonic filter use the whole session.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §6.3; Borrador Secciones pendientes 23-11-2026.md §4.8.2 -->

### 3.7 Inference and decision rules

The unit of analysis is the person. For each person we compute the AUC and compare models by the paired within-person difference, reporting the mean difference and the number of persons who improve. Uncertainty is estimated with a percentile bootstrap over persons (20,000 replicates, same seed for all contrasts) and a two-sided sign-flip permutation test (200,000 permutations). Primary contrasts within each stage are Holm-corrected [CITA PENDIENTE: Holm 1979]; secondary contrasts are reported uncorrected and described as descriptive. Decision rules (Table 3) were registered before running, with a practical margin of 0.02 AUC. The margin was proposed after several rounds of results, has no independent justification and is not approved by the supervisor; the relation of each interval to zero is always reported. The rule set has two features that condition its reading: "support" requires Holm while "inferior" does not (no written justification), and protocols did not fix precedence when a row meets two rules; the code applies support, inferior, conclusive null in that order. This affects eight attention rows: six labelled "inferior" and two labelled "support" also meet "conclusive null".

**Table 3.** Registered decision rules (margin 0.02 AUC).

| Decision | Condition |
|---|---|
| Support | Holm p < 0.05 and lower bound of 95% CI > 0 |
| Relevant effect | In addition, lower bound of 95% CI > 0.02 |
| Conclusive null | 90% CI within (−0.02; +0.02) |
| Inferior | Upper bound of 95% CI < 0; does not require Holm; takes precedence over conclusive null |
| Inconclusive | Any other case |

In tests against 0.5, "relevant effect" only means that the AUC's lower bound exceeds 0.52. Person-level AUCs from cross-validation are not independent and the person bootstrap ignores training-set variation, so intervals describe these 41 persons with these models and may be optimistic for new persons.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §6.4, §7.7; Borrador Secciones pendientes 23-11-2026.md §4.8.3 -->

### 3.8 Registration and status of the evidence

From 16-11-2026, each modelling stage had a protocol committed to version control before its predictions were obtained, and was run once (the first version of the V3 closure was stopped by a code review). There is no external time-stamped registry, so this orders the work but is not a preregistration. Most stages were *registered but directed*: specified after seeing earlier results on the same participants (Table S1 [PENDIENTE: traceability table as supplementary]). In particular, the shifted-history analysis was registered on 16-11 after seeing that the full history exceeded the placebo in arousal; the position control of 18-11 and phase 2 of 22-11 are post hoc. The 14-12-2026 stage comparing sequence architectures was protocol-registered before running and recomputed with separate code (identical figures and decisions). Code reviews and recomputations were performed with an automated assistant at the author's request; they are not third-party reviews. All 41 participants had been consulted before; no result was obtained on new participants.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §6.5, §6.6; repos/Tesis_MDS/documentacion/Cierre_Experimental_Final_23-11-2026.md (Trazabilidad); repos/Tesis_MDS/resultados/modelos_temporales_41p_14-12-2026/INFORME.md; AUDITORIA_RESULTADOS.md -->

**Planned follow-up analyses.** Two follow-ups were protocol-registered on 16-12-2026, after seeing the 14-12 stage and its audit, and are therefore directed. Each is run once and reported whatever its outcome. S1 (continuous context) changes only the history: every window of the same person and recording starting within the previous 31 s, without resetting at segment, stimulus or gap boundaries (median history 24 windows in attention and 27 in arousal, versus 5 and 9). Its primary family is each sequence architecture against the HGB given the same continuous-history summary (8 tests, Holm). Because continuous history crosses stimulus boundaries, it can signal that the page has just changed, which overlaps with the position pattern of the attention label; this was declared before running. S2 (nested search), registered before S1 results were known, uses the first partition only: within each outer fold, five training participants form an inner validation set on which each network chooses dropout {0.1, 0.3}, learning rate {0.001, 0.0003} and epochs {4, …, 24}, and each HGB chooses leaves {7, 15, 31} and learning rate {0.05, 0.1}; the chosen configuration is refitted on all training participants of the fold. Its primary family is each architecture against the nested HGB with history (8 tests, Holm). <!-- fuente: repos/Tesis_MDS/resultados/contexto_continuo_41p_16-12-2026/protocolo.json; repos/Tesis_MDS/resultados/busqueda_anidada_41p_16-12-2026/protocolo.json -->

## 4. Results

All values are per-person AUCs or paired AUC differences with 95% CIs in brackets unless stated otherwise.

### 4.1 Effect of recent history

Adding history improved the HGB in both targets (Table 4). The two rows per target measure the same contrast; the five-partition estimate mainly changes precision. In attention, the lower bound moves from 0.018 to 0.021 and crosses the margin; this label should not be read as different from its neighbour. In arousal, the interval stops including zero; across partitions the 22-11 difference ranges from +0.028 to +0.047, and not every per-partition interval excludes zero. The repetition is not independent (same 41 persons, contrast already seen positive in three alternative partitions on 16-11).

**Table 4.** HGB with up to 32 windows of history minus HGB with the current window.

| Target | Partitions | Without history | With history | Difference | Improve | Holm p | Decision |
|---|---|---|---|---|---|---|---|
| Attention | One (16-11) | 0.684 | 0.710 | +0.026 [+0.018; +0.035] | 36/41 | 0.00001 | Support |
| Attention | Five, averaged (22-11) | 0.683 | 0.712 | +0.029 [+0.021; +0.037] | 36/41 | < 0.0001 | Relevant effect |
| Arousal | One (16-11) | 0.529 | 0.563 | +0.034 [−0.001; +0.069] | 24/41 | 0.066 | Inconclusive |
| Arousal | Five, averaged (22-11) | 0.518 | 0.554 | +0.036 [+0.010; +0.065] | 23/41 | 0.021 | Support |

With session time added to both models (registered control), the difference was +0.032 [+0.024; +0.040] in attention (37/41; relevant effect) and +0.026 [−0.006; +0.056] in arousal (27/41; Holm p 0.111; inconclusive); this control only removes a session trend common to persons. Refitting the attention teacher without the evaluated persons gave +0.024 [+0.015; +0.034] (34/41). In arousal the effect is uneven: median +0.014, 23 of 41 improve, and one person with only 26 labelled windows contributes 0.009 of the 0.036 (without the most influential person: +0.028 [+0.006; +0.050]; unregistered sensitivity). On the original split (V3 closure), the attention contrast was +0.018 [+0.009; +0.027] in training (25), +0.020 [−0.003; +0.042] in validation (8) and +0.029 [+0.004; +0.052] in test (8); the arousal contrast included zero in all three (+0.016 [−0.036; +0.070], +0.059 [−0.004; +0.131], +0.033 [−0.021; +0.094]).

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §7.1; repos/Tesis_MDS/resultados/cierre_final_41p_16-11-2026/INFORME.md; repos/Tesis_MDS/resultados/reapertura_41p_22-11-2026/INFORME.md; repos/Tesis_MDS/resultados/cierre_v3_16-11-2026/INFORME.md -->

### 4.2 Attention: the history gain is elapsed time in the stimulus

A placebo history from other stimuli of the same person improved as much as the real history (placebo minus none: +0.027 [+0.018; +0.035]; real minus placebo: −0.000 [−0.003; +0.003], 90% CI [−0.003; +0.003], conclusive null). Calibration with the first minutes of the person's session added only +0.001 to +0.004, so person context did not explain it either. The placebo preserves history length, which encodes time in the stimulus, and the prevalence of the high class depends on that time: 0.51 in the first second, 0.37–0.38 in the second and third, 0.53 between 9 and 12 s and 0.62 from 12 s onward.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §7.2; repos/Tesis_MDS/resultados/cierre_robustez_41p_16-11-2026/INFORME.md; repos/Tesis_MDS/resultados/ampliacion_41p_16-11-2026/INFORME.md -->

**Table 5.** Attention: history versus position in the stimulus.

| Contrast | 18-11 (post hoc, one partition) | 22-11, phase 3 (registered, five partitions) |
|---|---|---|
| (Current + position) − current | +0.028 [+0.021; +0.035] · 36/41 | +0.028 [+0.021; +0.036] |
| History − (current + position) | −0.002 [−0.006; +0.002] | +0.001 [−0.003; +0.004] |
| (History + position) − (current + position) | −0.001 [−0.004; +0.002] | +0.001 [−0.002; +0.005] · 21/41 · conclusive null |
| Same, within the same stimulus | — | −0.000 [−0.003; +0.003] · 22/41 · conclusive null |

A model with the current window and a single number, seconds in the stimulus, performs like the full history model (0.711 vs 0.712; with both, 0.713). The registered contrast (+0.001 [−0.002; +0.005]) would be a conclusive null under any margin of 0.005 or more, so this result does not depend on the chosen margin. Position alone, without physiology, reaches 0.598 [0.581; 0.614]. Detection itself is not a position artefact: comparing only same-position windows, AUC without history is 0.677 [0.654; 0.699], versus 0.684 unstratified in the same partition; within the same stimulus it is 0.684 [0.667; 0.700] versus 0.683 overall (descriptive; that stratum uses about 2% of pairs). In the temporal curve (secondary), windows 6–96 s earlier never added more than a same-person placebo: differences ranged from −0.003 to −0.012, conclusive null at 6 and 12 s and "inferior" by small amounts at 48 and 96 s against both placebos (e.g. 48 s vs scattered placebo −0.012 [−0.020; −0.005]). With the position-corrected label, position alone no longer predicts (0.504 [0.498; 0.510]), detection drops little (0.675 vs 0.683; registered decision "inferior", −0.008 [−0.015; −0.001], Holm p 0.055, at the edge) and the history gain falls to +0.010 [+0.006; +0.015], and to +0.004 [+0.000; +0.009] with position (conclusive null, Holm p 0.055).

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §7.2; repos/Tesis_MDS/resultados/explicativo_posicion_41p_18-11-2026/INFORME.md; repos/Tesis_MDS/resultados/reapertura_fase3_41p_22-11-2026/INFORME.md; repos/Tesis_MDS/resultados/reapertura_41p_22-11-2026/INFORME.md (curva_temporal.csv); repos/Tesis_MDS/resultados/enfoques_41p_22-11-2026/INFORME.md -->

### 4.3 Arousal: shifted history versus placebo, temporal reach and controls

The arousal label is persistent: the label 6 s earlier in the same stimulus predicts the current one with AUC 0.680 [0.634; 0.724] (5,035 pairs, 40 persons), against 0.535 [0.519; 0.552] in attention (descriptive). The full history exceeded the placebo by +0.038 [+0.006; +0.068] (26/41; Holm p 0.043), and the placebo added nothing over no history (−0.004 [−0.030; +0.024]). After seeing this result, a shifted history excluding the six most recent windows was registered (same persons, same partition). It exceeded an equivalent placebo by +0.046 [+0.018; +0.073] (28/41; Holm p 0.004) and the no-history model by +0.053 [+0.022; +0.083]. The registered decision is "support", not "relevant effect", because the lower bound is 0.018, just below the margin. With five windows shifted (1 s overlap) the difference vs placebo was +0.040 [+0.012; +0.066]. The shift does not avoid overlap with the tonic filter's support.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §7.3; repos/Tesis_MDS/resultados/cierre_robustez_41p_16-11-2026/INFORME.md; repos/Tesis_MDS/resultados/ampliacion_41p_16-11-2026/INFORME.md -->

**Table 6.** Arousal: history contrasts and controls.

| Contrast | Status | Difference | Holm p | Decision |
|---|---|---|---|---|
| Full history − placebo (16-11) | Registered, directed | +0.038 [+0.006; +0.068] | 0.043 | Support |
| Shifted history (6 windows) − placebo (16-11) | Registered after seeing the row above | +0.046 [+0.018; +0.073] | 0.004 | Support |
| 6-s band − scattered placebo (22-11) | Secondary, one partition, 40 persons | +0.047 [+0.017; +0.078] | 0.017 | Support |
| 12-s band − scattered placebo | Secondary | +0.024 [−0.011; +0.060] | — | Inconclusive |
| 24-s band − scattered placebo | Secondary | +0.004 [−0.033; +0.042] | — | Inconclusive |
| 48-s band − scattered placebo | Secondary | −0.023 [−0.053; +0.010] | — | Inconclusive |
| 96-s band − scattered placebo | Secondary | +0.019 [−0.016; +0.053] | — | Inconclusive |
| Q1 (History + position) − (current + position) | Registered, directed | +0.032 [+0.004; +0.059] (unadjusted p 0.027) | 0.108 | Inconclusive |
| Q2 Same, within the same stimulus | Registered, directed | +0.009 [−0.020; +0.037] | 1.00 | Inconclusive |
| History − none, same stimulus pairs | Post hoc | +0.054 [+0.015; +0.094] | 0.022 | Support (descriptive) |
| History − none, same session minute | Post hoc | +0.058 [+0.027; +0.092] | 0.003 | Relevant effect (descriptive) |
| History − none, same position | Post hoc | +0.027 [−0.003; +0.059] | 0.092 | Inconclusive |

Only the 6-s band reaches support. No interval of the curve fits within ±0.02, so the curve does not show that the effect disappears at longer lags; the contrast falls by 0.010 per doubling of the lag [−0.018; −0.003] (single unadjusted test). At 6 s, 73% of the band's windows belong to the same stimulus as the current window (0% from 48 s), so the curve mixes temporal proximity with stimulus identity. Results were similar against the block placebo (6 s: +0.053 [+0.026; +0.081], post hoc). Within the same stimulus, elapsed time alone improves prediction (+0.049 [+0.027; +0.072]) and history was not shown to exceed it (+0.005 [−0.025; +0.035]); these within-stimulus AUCs use 2–3% of pairs and have little power, so they show neither that the history gain reduces to elapsed time nor that it does not.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §7.3; repos/Tesis_MDS/resultados/reapertura_41p_22-11-2026/INFORME.md; repos/Tesis_MDS/resultados/reapertura_fase2_41p_22-11-2026/; repos/Tesis_MDS/resultados/reapertura_fase3_41p_22-11-2026/INFORME.md -->

**Configuration selection and person subsets.** The 15 leaves for arousal were chosen with the 25 training participants by mean internal AUC over contexts of 1, 8 and 32 windows, and the 32-window model decided it (0.5311 with 15 leaves vs 0.4994 with 7; history minus no history −0.013 with 7 leaves and +0.019 with 15). These 25 are among the 41 later evaluated. Most HGB history contrasts concentrate in them (Table 7; descriptive, unregistered); between-group differences were not significant in any of nine contrasts (e.g. main contrast of 16-11, p = 0.15; Welch tests, unregistered). The shifted history vs placebo and the GRU history contrast, which do not depend on that choice in the same way, are positive in both groups. On the original split, the pattern had been the reverse. A sensitivity with 7 leaves or nested selection was not run (see S2).

**Table 7.** Arousal contrasts by person group (descriptive, unregistered).

| Contrast | 41 persons | 25 used for selection | 16 remaining |
|---|---|---|---|
| Main, one partition (16-11) | +0.034 | +0.055 [+0.012; +0.101] | +0.001 [−0.052; +0.055] |
| Main, five partitions (22-11) | +0.036 | +0.046 [+0.012; +0.086] | +0.021 [−0.017; +0.060] |
| History − placebo (16-11) | +0.038 | +0.057 [+0.023; +0.092] | +0.008 [−0.048; +0.058] |
| Shifted history (6) − placebo | +0.046 | +0.035 [+0.003; +0.064] | +0.064 [+0.015; +0.115] |
| GRU up to 32 − GRU one window | +0.051 | +0.045 [+0.007; +0.083] | +0.059 [+0.014; +0.101] |

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §7.5; repos/Tesis_MDS/documentacion/Cierre_Experimental_Final_23-11-2026.md (Auditoría de código, tabla por grupo) -->

### 4.4 Sequence architectures versus a static model with history summary

On 16-11 (one partition, secondary, uncorrected), the GRU with history did not add a relevant effect over its one-window control in attention (+0.008 [−0.004; +0.020]; 90% CI within ±0.02) and scored 0.040 below the HGB with history (−0.040 [−0.055; −0.027]; 9/41). In arousal, the GRU with history exceeded its one-window control (+0.051 [+0.021; +0.080]; 28/41; unadjusted p 0.002), which measures history within the GRU, while the contrast for order itself (GRU − HGB, both with history) was inconclusive (+0.020 [−0.017; +0.057]).

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §7.4; repos/Tesis_MDS/resultados/cierre_final_41p_16-11-2026/INFORME.md -->

The registered stage of 14-12-2026 compared LSTM, BiLSTM, TCN and Transformer models, receiving the ordered history, with the static HGB receiving the current window plus the mean and SD of the same history, on the same rows, labels, five partitions and person weighting. The HGB contrast with versus without history reproduced the 22-11 primary contrast exactly (attention +0.0290 [+0.0212; +0.0368]; arousal +0.0364 [+0.0103; +0.0647]).

**Table 8.** Mean per-person AUC by model (five partitions, 14-12-2026).

| Model | Attention | Arousal |
|---|---|---|
| HGB without history | 0.683 [0.666; 0.699] | 0.518 [0.491; 0.545] |
| HGB with history | 0.712 [0.695; 0.728] | 0.554 [0.523; 0.586] |
| GRU | 0.672 [0.651; 0.692] | 0.566 [0.526; 0.605] |
| LSTM | 0.672 [0.649; 0.692] | 0.571 [0.529; 0.613] |
| BiLSTM | 0.683 [0.663; 0.703] | 0.586 [0.545; 0.626] |
| TCN | 0.683 [0.664; 0.702] | 0.562 [0.525; 0.599] |
| Transformer | 0.685 [0.666; 0.703] | 0.582 [0.541; 0.622] |

**Table 9.** Primary contrasts, sequence model minus HGB with history (eight tests, Holm).

| Contrast | Attention | Improve | Decision | Arousal | Improve | Decision |
|---|---|---|---|---|---|---|
| LSTM − HGB with history | −0.040 [−0.057; −0.027] | 2/41 | Inferior | +0.017 [−0.020; +0.057] | 21/41 | Inconclusive |
| BiLSTM − HGB with history | −0.029 [−0.042; −0.017] | 9/41 | Inferior | +0.031 [−0.003; +0.068] | 28/41 | Inconclusive |
| TCN − HGB with history | −0.029 [−0.040; −0.019] | 8/41 | Inferior | +0.008 [−0.026; +0.044] | 23/41 | Inconclusive |
| Transformer − HGB with history | −0.027 [−0.038; −0.018] | 6/41 | Inferior | +0.028 [−0.003; +0.060] | 24/41 | Inconclusive |

In attention, all four architectures were inferior to the HGB with history (Holm p < 0.0001 in all four); the difference was negative in all five partitions for every architecture (between −0.051 and −0.023), and leaving out any single person kept the mean between −0.042 and −0.024. The networks performed at the level of the HGB *without* history (secondary contrasts −0.011 [−0.028; +0.003] for LSTM, +0.000 for BiLSTM and TCN, +0.002 [−0.010; +0.014] for Transformer). In arousal, all four contrasts were inconclusive (Holm p between 0.38 and 0.80), with positive point estimates, intervals including zero and signs that change across partitions (TCN from −0.008 to +0.028; BiLSTM from +0.012 to +0.052). Against the HGB without history, the networks were higher in arousal (e.g. BiLSTM +0.068 [+0.026; +0.111], Transformer +0.064 [+0.026; +0.103]), but these are secondary, unadjusted contrasts and not confirmatory; under Holm across the 18 secondary tests few would survive. Among networks, BiLSTM, TCN and Transformer exceeded the GRU in attention by about +0.011 to +0.013 (secondary, unadjusted). With these four architectures, the sequence models did not outperform the comparable static model: in attention they were worse, and in arousal neither advantage nor equivalence can be claimed. These conclusions hold for one fixed configuration per architecture without search or early stopping, whereas the HGB leaves were selected; the bias favours the HGB.

<!-- fuente: repos/Tesis_MDS/resultados/modelos_temporales_41p_14-12-2026/INFORME.md; repos/Tesis_MDS/resultados/modelos_temporales_41p_14-12-2026/AUDITORIA_RESULTADOS.md §4–§6 -->

**Fusion (secondary).** Among MLPs (one partition, uncorrected), late fusion exceeded early fusion in attention (+0.012 [+0.005; +0.021]); in arousal no difference was shown (+0.006 [−0.032; +0.042]). With HGB on the original split the sign was the opposite (training −0.010 [−0.018; −0.003]), and the late-fusion MLP scored 0.024 below the early-fusion HGB on the same representation (0.686 vs 0.710; [−0.038; −0.012]). No fusion strategy can be preferred from these data.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §7.6; repos/Tesis_MDS/resultados/ampliacion_41p_16-11-2026/INFORME.md -->

### 4.5 Attention: what the EEG detects

Without history, EEG alone detected the attention pseudo-label in all 41 participants (Table 10, B1); GSR alone detected it weakly (0.545) and added nothing to EEG (B3, conclusive null). The most informative EEG variables were those that typically carry ocular signatures: slow power (delta, theta) and amplitude (0.673) and frontal channels (0.675), versus alpha and beta (0.593) and posterior channels (0.602). The EEG model's probability correlated mostly with gaze path length (mean per-person Spearman 0.41), then dispersion (0.30) and total fixation duration (0.29); with pupil, −0.09. A shuffled-label control gave 0.496 [0.482; 0.510].

Removing three ocular independent components (median 3.5% of variance) lowered the AUC from 0.681 to 0.621 (L1); removing three non-ocular components (median 72% of variance) left it at 0.674 (drop 0.007 [−0.001; +0.015]). The drop is about a third of what the model has above chance (0.060 of 0.181), and the cleaned model remained above chance in all 41 participants (L3). The drop grew with the number of removed components and levelled off: 0.661 with one, 0.638 with two, 0.621 with three, 0.613 with four. Alpha–beta detection, which seemed least exposed, also fell (0.593 to 0.547; L4). The cleaning was partial: the median maximum channel–blink correlation fell from 0.28 to 0.08, the cleaned model's probability still correlated with path length (Spearman 0.28), ocular scores were low (median 0.38, 0.23, 0.17 and 0.13 for the first four components), and the 1–15 Hz score cannot identify the saccadic spike potential (roughly 20–90 Hz; Keren et al., 2010). After cleaning, frontal still exceeded posterior channels (+0.059) and slow power exceeded alpha–beta (+0.055).

**Table 10.** Attention from EEG: signal contributions, ocular cleaning and raw-signal CNN (registered, five partitions; current window).

| Test | Contrast | Difference | In favour | Decision |
|---|---|---|---|---|
| B1 | EEG only − 0.5 | +0.181 [+0.164; +0.197] | 41/41 | Relevant effect |
| B2 | GSR only − 0.5 | +0.045 [+0.030; +0.062] | 36/41 | Relevant effect |
| B3 | (EEG + GSR) − EEG only | +0.002 [−0.001; +0.005] | 24/41 | Conclusive null |
| L1 | Original EEG − cleaned EEG | +0.060 [+0.044; +0.075] | 39/41 | Relevant effect |
| L2 | Control-cleaned EEG − ocular-cleaned EEG | +0.054 [+0.037; +0.070] | 37/41 | Relevant effect |
| L3 | Cleaned EEG − 0.5 | +0.121 [+0.107; +0.135] | 41/41 | Relevant effect |
| L4 | Cleaned alpha–beta − original alpha–beta | −0.045 [−0.059; −0.032] | 6/41 | Inferior |
| R1 | CNN − HGB, original EEG | +0.035 [+0.023; +0.047] | 32/41 | Relevant effect (Holm p < 0.0001) |
| R2 | CNN − HGB, cleaned EEG | +0.028 [+0.013; +0.043] | 30/41 | Support (Holm p 0.0017) |
| R3 | CNN original − CNN cleaned | +0.067 [+0.053; +0.082] | 39/41 | Relevant effect (Holm p < 0.0001) |

The EEGNet-type CNN reached 0.716 [0.697; 0.735] on the original EEG versus 0.681 [0.664; 0.697] for the HGB, and 0.649 [0.630; 0.667] versus 0.621 [0.607; 0.635] on cleaned EEG. Its detection depends on ocular components (it loses 0.067, R3, without its own control) and its probability correlates more with path length than the HGB's (Spearman 0.48 vs 0.41; 0.33 after cleaning). Its advantage over the HGB, however, persists with cleaned EEG (+0.028 vs +0.035); the difference between the two advantages, unregistered, is +0.007 [−0.005; +0.020]. R1 clears the margin minimally (lower bound 0.023; about 0.020 without the two most favourable persons), and the CNN received per-person, per-channel scaling that the HGB did not, so its advantage cannot be attributed to architecture.

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §7.7, §7.9, §7.10; repos/Tesis_MDS/resultados/enfoques_41p_22-11-2026/INFORME.md; repos/Tesis_MDS/resultados/limpieza_ocular_41p_23-11-2026/INFORME.md; repos/Tesis_MDS/resultados/red_cruda_41p_23-11-2026/INFORME.md -->

### 4.6 Arousal: current window, stimulus and person

No current-window model was clearly above chance for arousal (Table 11). The CNN–HGB comparison (R4: −0.025 [−0.055; +0.003], Holm p 0.0995, inconclusive) changed sign in one of five partitions and would become "inferior" by removing any of five specific persons. A stimulus-level model (unit: segment, target: majority label, 1,589 segments) reached 0.587 [0.550; 0.622], the highest arousal AUC, but did not demonstrably exceed averaging the window-level history model (C2, +0.020 [−0.007; +0.046]) or stimulus duration alone (0.535 [0.488; 0.583]; C3 +0.048 [−0.014; +0.109]); it uses all windows of the segment, including later ones, and is not causal. Adding to training the labelled windows from the first 40% of the evaluated person's session improved the general history model by +0.045 [+0.023; +0.069] (30/40; Holm p 0.0004), but this adaptation is offline: calibration labels are defined with the full-session median and therefore inform the evaluated part, which is the end of the session — a different sample from other analyses. Even with adaptation and history, AUC is 0.587. Per-person detectability was stable between alternating halves of the session (Spearman 0.66 [0.44; 0.80] in arousal; 0.76 [0.58; 0.86] in attention), while per-person history gain was not reliable (0.25 [−0.04; 0.51] and 0.30 [−0.05; 0.61]).

**Table 11.** Arousal from the current window (five partitions).

| Model | AUC | Persons above 0.5 |
|---|---|---|
| HGB, EEG only | 0.524 [0.497; 0.550] | 26/41 |
| HGB, EEG + gaze + pupil | 0.518 [0.491; 0.545] | 22/41 |
| CNN, raw EEG | 0.498 [0.478; 0.518] | 20/41 |

<!-- fuente: documentos/01 Tesis MDS/Escritura/Borrador Resultados y Discusión 23-11-2026.md §7.11; repos/Tesis_MDS/resultados/red_cruda_41p_23-11-2026/INFORME.md; repos/Tesis_MDS/resultados/enfoques_41p_22-11-2026/INFORME.md -->

### 4.7 Follow-up S1: continuous context

Giving the networks a continuous 31-s history (median 24 windows in attention and 27 in arousal, versus 5 and 9; crossing a stimulus boundary in 95% and 92% of rows) did not help them. Against the HGB given the same continuous-history summary, the four architectures remained inferior in attention (LSTM −0.037 [−0.052; −0.024]; BiLSTM −0.042 [−0.058; −0.027]; TCN −0.028 [−0.041; −0.016]; Transformer −0.027 [−0.039; −0.015]; Holm p ≤ 0.0001; negative in all five partitions) and inconclusive in arousal (−0.021 to +0.010, Holm p = 1). In attention, continuous history lowered every model relative to segment-reset history (HGB −0.014 [−0.021; −0.007], secondary, uncorrected). The audit traced this to elapsed time in the stimulus: with segment-reset history, its length encoded how long the page had been on screen; within position strata the HGB difference was +0.0002. The networks' disadvantage against the HGB persisted within position strata (−0.031 to −0.044), so it is not explained by short sequences or by position.
<!-- fuente: repos/Tesis_MDS/resultados/contexto_continuo_41p_16-12-2026/INFORME.md; AUDITORIA_RESULTADOS.md -->

### 4.8 Follow-up S2: nested hyperparameter search

With hyperparameters chosen inside each training fold (first partition), the HGB with history did not change (attention −0.001 [−0.004; +0.003] relative to its fixed configuration), so its advantage was not a product of tuning. LSTM, BiLSTM and TCN did not change either and remained inferior to the nested HGB in attention (−0.037 [−0.058; −0.021], −0.034 [−0.055; −0.017], −0.026 [−0.038; −0.015]; Holm p ≤ 0.0002). The Transformer improved with tuning (+0.012 [+0.006; +0.018], secondary, uncorrected) and came close to the HGB (−0.011 [−0.023; −0.001]); this meets the registered "inferior" rule, which does not require Holm, but its Holm-adjusted p was 0.24, so it is reported as inferior without adjusted significance. In arousal all four contrasts were inconclusive (+0.004 to +0.014, intervals about ±0.05), and inner selection was noisy (inner–outer optimism 0.054–0.091 for networks).
<!-- fuente: repos/Tesis_MDS/resultados/busqueda_anidada_41p_16-12-2026/INFORME.md; AUDITORIA_RESULTADOS.md -->

### 4.9 Follow-up S3: broad nested search

A broad search with all selection inside each training fold (48 candidates over four history representations and three model families, plus top-3/top-5 ensembles; five partitions) improved on the registered HGB with history in both tasks: attention 0.727 [0.711; 0.742] versus 0.712, difference +0.015 [+0.010; +0.020], 31/41 persons, Holm p < 0.0001; arousal 0.580 [0.543; 0.614] versus 0.554, +0.026 [+0.004; +0.048], 29/41, Holm p = 0.030. Both meet the registered "support" rule and neither reaches the "relevant effect" margin. The search almost always chose HGB ensembles on the continuous multiscale history (R4). In attention, the gain is not position information (within position strata it grows to +0.019 [+0.013; +0.026]), but it is concentrated at the start of each page (+0.078 in the first window, +0.025 in the second, near zero from the fourth), where continuous history sees the end of the previous page and the attention pseudo-label is highly persistent. In arousal, the gain equals that of continuous history alone: against the HGB with continuous history of S1 the difference is +0.003 [−0.016; +0.022].
<!-- fuente: repos/Tesis_MDS/resultados/busqueda_amplia_41p_16-12-2026/INFORME.md; AUDITORIA_RESULTADOS.md -->

## 5. Discussion

### 5.1 Disjoint signals are not physiologically independent

The non-circularity rule was satisfied at the level of input signals: no signal used to build a label was an input for predicting it. The attention student nevertheless learned much of its task from the ocular behaviour that defined the label, because the EEG records that behaviour. The topography in these recordings follows the expected ocular pattern (blink response around 150 µV frontopolar, decreasing posteriorly; opposite-sign horizontal gaze at lateral frontal channels), the most informative EEG features are the ones known to carry ocular artefact, and removing three components ranked by their relation to gaze and blinks removes about a third of the above-chance detection, while removing far more variance with a control barely changes it.

We read 0.060 as a lower bound on the ocular contribution, with two opposing objections that the design cannot separate. On one side, cleaning was partial: residual blink correlation, residual association with path length, low ocular scores and no targeting of the saccadic spike potential (Keren et al., 2010), with the remaining detection keeping the spatial and spectral pattern of the artefact. On the other side, with 11–16 usable channels three components are 19%–27% of the dimensions and can carry non-ocular frontal activity; ICA under free viewing can remove brain activity (Dimigen, 2020; Jung et al., 2000). The remaining detection (0.621; 0.55–0.56 for alpha–beta or posterior channels) has at least six candidate sources: residual ocular artefact, muscle activity (Goncharova et al., 2003), fixation-related visual responses (Dimigen et al., 2011), posterior alpha modulation (Klimesch, 2012) — which presupposes measurable alpha, not checked here —, blinks, which both interrupt the fixations used by the label and produce the largest EEG deflection, and channel-quality variables. Because the label is defined by ocular behaviour, the physiological sources covary with it. These data therefore do not allow us to claim that the model detects what is *attended*, nor that there is a cerebral marker of attention; the detected quantity is a gaze-behaviour pseudo-label, i.e. what is *observed*.

The CNN result sharpens the point. A model that learns from the raw EEG detects better and depends at least as much on ocular components, plausibly because ocular artefacts have characteristic waveforms and spatial derivations (e.g. the difference between lateral frontal channels) that a convolutional network can learn (Lawhern et al., 2018) and band-power features average out; per-person scaling is an equally plausible, untested alternative. Higher model capacity does not change what is detected. For pseudo-labelling studies in general, the implication is that a disjoint-signal design must be accompanied by a test of physiological coupling between the label's source and the student's inputs, or by a label that does not depend on the coupled signal (e.g. task performance), or by a design that holds the coupled behaviour constant across conditions.

### 5.2 Recent history: elapsed time in attention, a modest and fragile gain in arousal

In attention, the history model's advantage was stable and present in almost every participant, but it did not come from the physiology of preceding windows. A placebo history reproduced it, a single number (seconds in the stimulus) reproduced it, and with that number in the model the history added +0.001 [−0.002; +0.005]. The most coherent reading is that the Attention Score has a systematic structure at the start of each page — a drop at 2–3 s followed by a rise — which the history model captured through history length. Because the label is built from fixations and gaze, this may reflect gaze reorientation after a page change, i.e. the observed rather than the attended. Other explanations were not separated: summing complete fixation durations while windows do not cross stimulus changes shortens durations at page onset; late positions exist only in long stimuli, mixing time with stimulus type; and loading time, blank screens or page scrolling are not documented. The general lesson is that a gain from a history model can come from elapsed time in the stimulus rather than from previous signals, which is visible only with a placebo and an explicit position control.

In arousal, the evidence is bounded. The best-supported contrast — history excluding the label's averaging windows exceeds a placebo by +0.046 — was positive in both person groups, but it was specified after seeing the full-history placebo result on the same persons and partition, and its lower bound (0.018) sits just below the margin. Its reading is limited in three ways. First, the shifted history still overlaps the support of the bidirectional tonic filter, which carries about a quarter of the label's dominant component before the averaging windows; the contrast does not separate "past physiology predicts later arousal" from "physiology at one moment relates to concurrent GSR that the later label still contains". Second, the placebo comes from other stimuli, so the contrast does not separate prior physiology from belonging to the same page; gaze and pupil inputs depend on page content, and in 79% of arousal segments all windows share the same label. Third, a GSR response to each stimulus change, with typical latencies of 1–3 or 1–5 s and slow decay (Benedek & Kaernbach, 2010), would by itself make elapsed time — and a history summary that encodes it — predictive within the stimulus; GSR aligned to stimulus onset was not examined. Controls for session time, position and same-stimulus comparisons kept the sign but were inconclusive, and the temporal curve supports only the 6-s band. The simple with-versus-without contrast is fragile (inconclusive on one partition, support when averaging five; median gain +0.014; concentrated in the persons used for configuration selection). What history most plausibly adds is a better estimate of a state that lasts seconds; the label itself resembles the label 6 s earlier.

### 5.3 Sequence models did not beat a summary of the same history

Five sequence architectures received the ordered history; none outperformed the HGB given its mean and SD. In attention, where the history gain is elapsed time, the registered contrasts were inferior and the networks did not even recover the gain that the HGB extracted from the summary, staying at the HGB-without-history level. In arousal, point estimates favoured the networks, but intervals included zero and signs changed across partitions. Three features of the design limit the generality of this result. The effective history is short (median 5 windows in attention), so there is little order to learn; the networks had one fixed configuration without search or early stopping, while the HGB leaves were selected, a bias favouring the HGB; and the networks received the same engineered per-window features, not raw signals. "Inferior" therefore holds for this configuration and this context length, not for the architectures in general. Sections S1 and S2 address the first two limits [results pending]. A practical reading is that, with short segments and a few dozen participants, a strong tabular model with simple history statistics is a demanding baseline that temporal architectures should be required to beat, together with the placebo and position controls above.

### 5.4 Arousal was not detectable from the other signals in the current window

No current-window model exceeded chance clearly, and the EEG did not demonstrate a contribution. Four explanations are not separated. The label may reflect arousal poorly: it is essentially the session-relative tonic GSR level, without external validation or artefact control on the raw signal. EEG quality as a record of brain activity was not established, so "the EEG carries no information on the Arousal Score" cannot be distinguished from "this recording does not allow it". The time scales differ: a 2-s EEG window against a slow, session-relative level that changes over tens of seconds. And the documented EEG–skin-conductance relation is tonic and between conditions (Barry et al., 2005, 2007), which does not imply window-by-window discrimination within a session; a screen session may also produce a narrow arousal range, which we did not measure. Pupil diameter on a screen whose brightness changes with content is dominated by light and near-focus responses as well as arousal (Mathôt, 2018), and no luminance correction was possible. Person adaptation produced the largest arousal gain, consistent with person-specific relations that a general model cannot exploit, but it is offline and evaluated on a different sample; even then AUC was 0.587. Absolute arousal AUCs (0.50–0.59) imply little practical utility with the current variables.

## 6. Limitations

**Sample and evaluation design.** All results come from the same 41 participants, including validation and test participants consulted in earlier stages; no result was obtained on new persons. The 41-person cross-validated design was adopted after a null result on the original split. Analyses after that change were registered before obtaining predictions but directed by earlier results, and some were post hoc; there is no external time-stamped registry. The arousal configuration (15 leaves) was decided by the history model using 25 of the 41 evaluated persons; a bias in favour of history is possible and not demonstrated. Cross-validation separates persons but not experimental groups, whose members saw stimuli in the same order. Holm correction was applied within each of twelve stages (plus the 14-12 stage), not across them; secondary contrasts are uncorrected. Eight rows depend on an unspecified precedence between decision rules. Person-bootstrap percentile intervals ignore dependence between cross-validated AUCs and training-set variation. Per-person AUC weighs all persons equally without a minimum number of windows (one influential person has 26 labelled arousal windows).

**Labels.** Pseudo-labels are offline, normalised over each person's full session (open decision), and not externally validated. The attention label is in practice gaze behaviour; whether a quieter gaze means more or less attention is not established; its support exceeds 2 s; blinks may enter it through gaze loss; and the PCA version was retained after seeing it was better predicted (open decision; it agrees with the equal-weight version in 66% of windows). The arousal label is essentially the session-relative tonic GSR level, its support extends beyond 6 s in both directions, the SCR count was not validated, and results refer to the 53% of windows it keeps (not page onsets or brief stimuli). Fewer than a third of attention windows are websites; stimulus content is undocumented.

**Signals and processing.** Synchronisation is by absolute clock, with an uncorrected EEG lag of 0.18–0.53 s whose effect was not measured. EEG reference, electrode type and impedances are not documented; no amplitude rejection or spectral check was done; the montage is inferred. Movement (accelerometer, mouse position) was not analysed. Ocular cleaning is partial, uses the whole session and selects components with the same gaze that defines the label. Two small known processing imprecisions (pupil validity fraction computed over all export rows; about 0.2% of fixations lost by index-only deduplication) were not corrected.

**Models.** Networks (GRU, LSTM, BiLSTM, TCN, Transformer, MLP, CNN) had no hyperparameter search; effective history was short (median 5 windows in attention, 9 in arousal); the CNN's loss on cleaning lacks its own control and its advantage is confounded with per-person scaling. The stimulus model is not causal and person adaptation is not usable online. Shifted-history models received an undeclared column encoding the shift.

**Open decisions.** The 0.02 margin, the attention label version (original vs position-corrected; PCA vs equal weights), full-session normalisation, the presentation of "emotion" as arousal, and the overall framing are open decisions of the thesis supervision and are used here provisionally.

## 7. Conclusion

A pseudo-labelling protocol that builds labels and predictions from disjoint signals avoids circularity by construction, but it does not guarantee physiological independence. In our data, about a third of the EEG detection of an ocular attention pseudo-label above chance depends on ocular components of the EEG — a lower bound, not a demonstration — and the rest cannot be attributed to a cerebral origin. A summary of recent signal history improved detection of both pseudo-labels, but in attention the gain was entirely elapsed time within the stimulus, and in arousal the evidence that previous physiology helps is bounded, directed, not separated from stimulus identity or from the label's temporal support, and in need of confirmation on new participants. Sequence architectures given the ordered history did not outperform a static model given its summary; for attention they were inferior in this configuration. The GSR-derived arousal pseudo-label was not detectable from the current window of the other signals. For studies that rely on pseudo-labels from physiological signals, we recommend testing the coupling between label source and student inputs, controlling history gains with a same-person placebo and elapsed time, and requiring temporal architectures to beat a strong static model given the same history summary.

---

## Data and code availability

[PENDIENTE: state whether the dataset (project Fondecyt 1231122) can be shared, under what conditions, and where; repository for code, protocols and results (`repos/Tesis_MDS`), with commit identifiers for each registered stage.]

## Author contributions

[PENDIENTE: CRediT statement for each author.]

## Funding

[PENDIENTE: confirm wording; data originate from project Fondecyt 1231122.]

## Ethics statement

[PENDIENTE: ethics committee approval, informed consent — not documented in the thesis notes; must be obtained from the project before submission.]

## Declaration of AI-assistant use

[PENDIENTE: wording according to journal policy and program rules. Facts to declare: code reviews before results and recomputations of results with separate code were performed with an automated AI assistant at the author's request, and are not third-party reviews; this manuscript draft was prepared with an AI assistant from the author's thesis drafts and checked by the author [confirmar].]

## Conflicts of interest

[PENDIENTE]

## References

*Only references verified in the thesis draft (RD, "Referencias") are used. Volume, issue and pages are missing and must be completed.*

- Barry, R. J., Rushby, J. A., Wallace, M. J., et al. (2005). Caffeine effects on resting-state arousal. *Clinical Neurophysiology*. https://doi.org/10.1016/j.clinph.2005.08.008
- Barry, R. J., Clarke, A. R., Johnstone, S. J., et al. (2007). EEG differences between eyes-closed and eyes-open resting conditions. *Clinical Neurophysiology*. https://doi.org/10.1016/j.clinph.2007.07.028
- Benedek, M., & Kaernbach, C. (2010). A continuous measure of phasic electrodermal activity. *Journal of Neuroscience Methods*. https://doi.org/10.1016/j.jneumeth.2010.04.028
- Critchley, H. D. (2002). Electrodermal responses: what happens in the brain. *The Neuroscientist*. https://doi.org/10.1177/107385840200800209
- Croft, R. J., & Barry, R. J. (2000). Removal of ocular artifact from the EEG: a review. *Neurophysiologie Clinique*. https://doi.org/10.1016/s0987-7053(00)00055-1
- Dimigen, O. (2020). Optimizing the ICA-based removal of ocular EEG artifacts from free viewing experiments. *NeuroImage*. https://doi.org/10.1016/j.neuroimage.2019.116117
- Dimigen, O., Sommer, W., Hohlfeld, A., et al. (2011). Coregistration of eye movements and EEG in natural reading: analyses and review. *Journal of Experimental Psychology: General*. https://doi.org/10.1037/a0023885
- Goncharova, I. I., McFarland, D. J., Vaughan, T. M., et al. (2003). EMG contamination of EEG: spectral and topographical characteristics. *Clinical Neurophysiology*. https://doi.org/10.1016/s1388-2457(03)00093-2
- Hipp, J. F., & Siegel, M. (2013). Dissociating neuronal gamma-band activity from cranial and ocular muscle activity in EEG. *Frontiers in Human Neuroscience*. https://doi.org/10.3389/fnhum.2013.00338
- Iwasaki, M., Kellinghaus, C., Alexopoulos, A. V., et al. (2005). Effects of eyelid closure, blinks, and eye movements on the electroencephalogram. *Clinical Neurophysiology*. https://doi.org/10.1016/j.clinph.2004.11.001
- Jung, T.-P., Makeig, S., Humphries, C., et al. (2000). Removing electroencephalographic artifacts by blind source separation. *Psychophysiology*. https://doi.org/10.1111/1469-8986.3720163
- Keren, A. S., Yuval-Greenberg, S., & Deouell, L. Y. (2010). Saccadic spike potentials in gamma-band EEG: characterization, detection and suppression. *NeuroImage*. https://doi.org/10.1016/j.neuroimage.2009.10.057
- Klimesch, W. (2012). Alpha-band oscillations, attention, and controlled access to stored information. *Trends in Cognitive Sciences*. https://doi.org/10.1016/j.tics.2012.10.007
- Lawhern, V. J., Solon, A. J., Waytowich, N. R., et al. (2018). EEGNet: a compact convolutional neural network for EEG-based brain–computer interfaces. *Journal of Neural Engineering*. https://doi.org/10.1088/1741-2552/aace8c
- Mathôt, S. (2018). Pupillometry: psychology, physiology, and function. *Journal of Cognition*. https://doi.org/10.5334/joc.18
- Plöchl, M., Ossandón, J. P., & König, P. (2012). Combining EEG and eye tracking: identification, characterization, and correction of eye movement artifacts in electroencephalographic data. *Frontiers in Human Neuroscience*. https://doi.org/10.3389/fnhum.2012.00278
- Yuval-Greenberg, S., Tomer, O., Keren, A. S., et al. (2008). Transient induced gamma-band response in EEG as a manifestation of miniature saccades. *Neuron*. https://doi.org/10.1016/j.neuron.2008.03.027

---

## Notas para Mario (en español)

### 1. Lo que requiere tu decisión (ninguna está tomada; no hay aprobación registrada del profesor)

1. **Margen práctico de 0,02** (decisión 2). De él dependen "efecto relevante" y "nulo concluyente". Quedan al filo: contraste principal de atención (límite inferior 0,021), red vs HGB (0,023), historial desplazado vs placebo (0,018). El nulo de atención con posición no depende del margen.
2. **Versión de la etiqueta de atención**: original vs corregida por posición (decisión 4) y *Modelo Profesor* con PCA vs pesos iguales (decisión 7). El paper usa la original con PCA; si cambia, hay que repetir todos los resultados de atención, incluidos los del 14-12.
3. **Normalización con la sesión completa** (decisión 6): el paper la declara como límite.
4. **"Emociones" como activación (*arousal*)** (decisión 3): el paper dice "arousal/activation" en todo el texto.
5. **Encuadre** (decisión 5): el paper usa el encuadre sugerido en el encargo (cuatro aportes) y no habla de "apoyo parcial a la hipótesis", porque en un paper no hace falta la lectura del criterio de la tesis. Confirmar si te parece bien o si el profesor prefiere otro.
6. **Cohorte nueva** (decisión 1): el paper se escribe con las 41 personas y lo declara.
7. **Términos del diseño**: la regla del vault dice no traducir *Modelo Profesor*/*Modelo Estudiante*/*Attention Score*/*Arousal Score*. En inglés usé "teacher (*Modelo Profesor*)" y "student (*Modelo Estudiante*)" en la primera mención y luego teacher/student; *Attention Score* y *Arousal Score* se mantienen. Decide si te sirve.
8. **Autoría, financiamiento, ética, disponibilidad de datos y declaración de IA**: todo queda como marcador. La información de participantes (edad, sexo, reclutamiento, consentimiento, comité de ética, criterio de los grupos, tarea e instrucciones, contenido de los estímulos) hay que pedirla al proyecto.
9. **Encuadre del punto 4 del encargo** ("activation was not predictable"): los datos dicen que no es detectable desde la ventana actual (≈0,50–0,52), pero con historial llega a 0,554 (respaldo) y las redes a 0,562–0,586 (descriptivo). Lo redacté como "no detectable desde la ventana actual y solo débilmente con historial". Confirmar.
10. **S1 y S2**: quedan como subsecciones-marcador en Resultados (4.7 y 4.8) y en Métodos (3.8). Hay que describir sus protocolos cuando estén registrados y decir si son dirigidos.
11. **Material suplementario**: propongo una Tabla S1 con la trazabilidad de etapas (anexo del RD) y los hiperparámetros de las redes (sacados del `protocolo.json` del 14-12, que no estaba entre las fuentes autorizadas y por eso no los copié).

### 2. Citas faltantes ([CITA PENDIENTE] en el texto)

- Pseudoetiquetado / supervisión débil en computación afectiva; co-training y aprendizaje multivista (el esqueleto lo marcaba "fuera del vault, sin verificar").
- Detección de atención por EEG en interacción humano-computador; detección multimodal con EEG + eye tracking.
- Detección de *arousal* con EDA/EEG; modelos dimensionales del afecto.
- GRU, LSTM, BiLSTM, TCN, Transformer para series fisiológicas; fusión temprana/intermedia/tardía; árboles con *boosting* como línea base tabular; scikit-learn (HistGradientBoosting).
- FastICA.
- Evaluación independiente del sujeto; *bootstrap* percentil; Holm (1979); pruebas de equivalencia con margen práctico.
- Una revisión que respalde (o no) la afirmación de novedad sobre los controles placebo y de posición.
- No usé Boucsein et al. (2012) porque el RD la marca "no citada; pendiente de lectura". Las 8 referencias contrastadas solo por resumen (Barry 2005 y 2007, Critchley 2002, Croft y Barry 2000, Iwasaki 2005, Keren 2010, Yuval-Greenberg 2008) siguen pendientes de lectura en texto completo; las usé solo para lo que el RD ya les atribuye. Faltan volumen, número y páginas de todas.

### 3. Revistas candidatas (verificar alcance, extensión, costo de publicación y política de IA antes de elegir)

- *IEEE Transactions on Affective Computing* (computación afectiva; exigente en novedad).
- *Biomedical Signal Processing and Control* (ML sobre señales fisiológicas).
- *Journal of Neural Engineering* (EEG y modelos; publica EEGNet).
- *Psychophysiology* o *Behavior Research Methods* (encajan con la advertencia metodológica sobre artefactos oculares y pseudoetiquetas).
- *IEEE Journal of Biomedical and Health Informatics*.
- *International Journal of Human-Computer Studies* (si se enfatiza el contexto de interacción).
- *Frontiers in Human Neuroscience* / *Frontiers in Neuroergonomics*, *Sensors* (MDPI) o *PLOS ONE* (acceso abierto, aceptan resultados nulos; revisar costos).

Todas deben comprobarse: no revisé sus políticas actuales.

### 4. Inconsistencias encontradas entre fuentes

1. **Reapertura de la experimentación.** El Cierre del 23-11 dice "No se entrenan modelos nuevos" y que reabrir requiere decisión explícita y protocolo registrado. La etapa del 14-12 tiene protocolo registrado y "aprobado por Mario", pero el Cierre no se actualizó y no consta decisión del profesor. Conviene dejar constancia en el Cierre/bitácora.
2. **Selección de hojas en la auditoría del 14-12.** El hallazgo 2 de `AUDITORIA_RESULTADOS.md` dice que las hojas se eligieron "por validación interna de train, que no incluía a las 41 personas". Según el RD (§6.5 y §7.5) y el Cierre, las 25 de entrenamiento son 25 de las 41 evaluadas. La frase de la auditoría es incorrecta o ambigua.
3. **Contexto efectivo "no declarado".** El INFORME y la auditoría del 14-12 dicen que el contexto efectivo corto no estaba declarado "ni en el protocolo ni en el borrador"; el RD §6.2 sí da las medias (7,8 y 12,6 ventanas), aunque no la mediana ni los porcentajes.
4. **Decisiones abiertas que afectan al 14-12.** El INFORME del 14-12 lista abiertas las decisiones 2, 4 y 6, pero sus resultados de atención usan el *Modelo Profesor* con PCA, así que también los afecta la decisión 7 (y la 3 y la 5 afectan la redacción).
5. **Corrimiento de las ventanas por el desfase.** El informe de montaje dice "entre un 12 % y un 25 %"; RD y SP dicen 9 %–26 % (calculado desde `personas.csv`). Usé 9 %–26 %.
6. **Número de estimaciones del contraste principal de activación.** El Cierre (auditoría final) dice "nueve veces… 3 de 9 intervalos incluyen el cero"; RD y Conclusiones dicen "varias veces, entre +0,028 y +0,047". No se contradicen, pero conviene unificar.
7. **GRU en la familia de arquitecturas.** El encargo agrupa a la GRU con las otras cuatro como "inferiores en atención". La GRU no estuvo en la familia principal del 14-12 (solo descriptiva: 0,672) y su contraste con el HGB con historial del 16-11 es secundario sin corrección (−0,040). En el paper la inferioridad registrada se atribuye solo a LSTM, BiLSTM, TCN y Transformer.
8. **Ventanas válidas vs etiquetadas.** SP §5.3 dice que 21.719 ventanas de las 41 personas cumplen a la vez todos los criterios de cobertura, pero hay 22.176 ventanas con etiqueta de atención usadas en los modelos. Probablemente la etiqueta de atención no exige cobertura en todas las señales y los faltantes se imputan; conviene verificarlo y describirlo en Métodos.
9. **Duración de fijaciones sobre 2.000 ms.** SP da 27,7 % de las 22.211 ventanas; RD da "cerca del 28 % de las ventanas etiquetadas". Compatibles, pero con denominadores distintos.
10. **Auditorías del 14-12.** El INFORME habla de "auditoría independiente" y la auditoría de "un agente independiente". Las demás fuentes aclaran que las auditorías se hicieron con un asistente automático y no son revisión de un tercero. Confirmar si esta también lo fue; el paper la describe como recálculo con código separado y la incluye en la declaración de uso de IA.

### 5. Notas de redacción

- Recuento: unas 11.500 palabras en el archivo completo (con tablas, referencias, marcadores y estas notas). El cuerpo, de la Introducción a la Conclusión, tiene unas 7.950 palabras sin tablas y unas 9.150 con tablas. El resumen tiene unas 250. Hay que recortar si la revista pide menos (candidatos: las Secciones 4.4 sobre fusión y 4.6 sobre adaptación a la persona podrían ir a material suplementario).
- Convertí comas decimales a puntos sin redondear. Donde el RD señala un redondeo doble en un INFORME (límites 0,017 y 0,044), usé la cifra corregida del RD.
- No se editó ningún otro archivo ni se hizo commit.
