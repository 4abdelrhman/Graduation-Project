# Phase 3 — Motion Analysis and Fall Classification

| Field | Value |
|---|---|
| Branch | `phase/3-motion-classification` |
| Duration | 5 weeks |
| Depends on | Phase 2 (tracks + 17 joints) |
| Unblocks | Phase 4 |
| Official reference | `Patient Fall DetectionV2.pdf` — Phase 3, Features 1/2/5, model table |
| Workstream | Modelling (WS-B) |

## Goal

Turn joint trajectories into 2-second windows, gate out static footage, compute STFT
features, and train a PyTorch sequence model that classifies fall vs ADL and fall
type. Report every result against a baseline ladder, on subject-independent splits.

## Inputs

- JSONL from Phase 2.
- `configs/default.yaml` (`window`, `model`).
- UP-Fall labels; NTU skeletons (optional pretraining).

## Outputs

- Cached windows: `(N, T, 17, C)` tensors + `labels.csv`
  (`window_id, video_id, subject_id, track_id, t_start, t_end, label, fall_type`).
- Trained checkpoints under `models/` (never committed).
- A results table: accuracy, macro-F1, per-class recall, sensitivity, specificity,
  confusion matrix, false alarms per monitored hour, AUPRC.
- An ablation table.

## Tasks

### Windowing and signal

- [ ] `src/window/motion_gate.py`
  - Motion energy = mean joint displacement per frame over the window.
  - Skip windows below `window.motion_gate.energy_thr`; log the skip fraction.
  - The threshold is `null` until Phase 4 calibration; use a provisional value and
    record it in `docs/ASSUMPTIONS.md`.
- [ ] `src/window/windowing.py`
  - `length_s = 2.0`, `overlap = 0.5` → hop = 1.0 s.
  - One window stream **per track**. Never mix tracks.
  - Emit `WindowRecord` with `video_id`, `subject_id`, `t_start`, `t_end`.
  - Keep a trailing partial window only if it is ≥ 50 % full; log the decision.
- [ ] `src/window/stft.py`
  - Channels: hip vertical position, torso angle, mean joint speed, bbox-height ratio.
  - `scipy.signal.stft` with a documented window length and overlap.
  - Return a fixed-shape array; pad short windows and mask the padding.
  - Document the frequency resolution: 2 s @ 30 fps ≈ 60 samples.

### Models (PyTorch)

- [ ] `src/models/cnn1d.py` — 1D-CNN over the time axis.
- [ ] `src/models/cnn_lstm.py` — CNN encoder → LSTM/GRU → dense heads.
- [ ] `src/models/multihead_cnn_attn.py` — shared trunk + attention + three heads:
  binary fall, fall type, ADL.
- [ ] All models accept `(B, T, J, C)` and return a dict of logits.
- [ ] `Masking`/mask tensor so padded frames are never read as motion.

### Data and training

- [ ] `src/train/splits.py`
  - `GroupKFold` on `subject_id`; **assert no subject appears in two folds**.
  - A test that fails if anyone introduces a random window split.
- [ ] `src/train/dataset.py` — PyTorch `Dataset` over cached windows; class weights.
- [ ] `src/train/labels.py` — UP-Fall mapping:
  - forward (hands) + forward (knees) → `forward`
  - backward → `backward`
  - sideways → `lateral`
  - fall sitting on an empty chair → `chair` (document whether it merges)
  - ADLs: walking, standing, sitting, lying, bending, picking up.
- [ ] `src/train/augment.py` — pose jitter, mirror (swap L/R joints **and** flip
  lateral labels), time-warp, speed change. Pose-level GAN is optional and last.
- [ ] `src/train/pretrain_ntu.py` — 60-class pretraining on NTU skeletons. **Stretch,
  time-boxed to 10 days.** If it slips, train from scratch and report the ablation.
- [ ] `src/train/finetune.py` — training loop, early stopping on validation AUPRC,
  checkpointing, seed control, CSV/JSON logs in `results/`.
- [ ] `src/train/baselines.py` — rung 1: threshold heuristic on pose features; rung 2:
  gradient boosting on handcrafted features.

### Evaluation

- [ ] `src/eval/metrics.py` — recall/sensitivity, precision, F1, specificity,
  per-class recall, confusion matrix, AUPRC, false alarms per monitored hour.
- [ ] `scripts/build_windows.py`, `scripts/train.py`, `scripts/evaluate.py`.

## Files

```
src/window/{__init__,motion_gate,windowing,stft}.py
src/models/{__init__,cnn1d,cnn_lstm,multihead_cnn_attn}.py
src/train/{__init__,splits,dataset,labels,augment,pretrain_ntu,finetune,baselines}.py
src/eval/{__init__,metrics}.py
scripts/{build_windows,train,evaluate}.py
tests/{test_windowing,test_motion_gate,test_splits,test_models,test_metrics,test_labels}.py
```

## Baseline ladder — report every model against all four rungs

1. Threshold heuristic on pose features
2. Gradient boosting on the same features
3. 1D-CNN / CNN+LSTM
4. Sequence model + augmentation

Without the ladder, a deep model cannot be shown to have earned its cost.

## Acceptance criteria

- [ ] Window length and stride are exact: 2.0 s, 1.0 s hop, at the configured fps.
- [ ] Windows never cross a track boundary; a test asserts it.
- [ ] The motion gate skips static segments on a test clip and reports the fraction.
- [ ] No random-window split exists anywhere (test asserts `GroupKFold` by subject).
- [ ] Subject-independent UP-Fall results exist with all metrics above.
- [ ] The sequence model beats rung 1 and rung 2, or the reason it does not is written
  down and reported honestly.
- [ ] Ablations: from-scratch vs NTU-pretrained; 1D-CNN vs CNN+LSTM; with/without
  attention head; with/without augmentation.
- [ ] Three random seeds are reported for every neural result (mean ± std).
- [ ] Training is reproducible from a committed script and config.

## Tests

| Test | Asserts |
|---|---|
| `test_windowing.py` | exact length/stride; per-track isolation; partial-window rule |
| `test_motion_gate.py` | static input gated; moving input kept |
| `test_splits.py` | subject appears in exactly one fold; random split raises |
| `test_models.py` | forward-pass shapes for all three models; mask is respected |
| `test_labels.py` | every UP-Fall activity maps to a defined label |
| `test_metrics.py` | known confusion matrix → known recall/precision/F1/FA-hour |

## Demo / evidence

```bash
python scripts/build_windows.py --config configs/default.yaml
python scripts/train.py --model cnn_lstm --seed 0
python scripts/evaluate.py --checkpoint models/cnn_lstm_seed0.pt
```

Attach to the PR: the baseline ladder table, the confusion matrix, the ablation table,
and the exact command that produced each.

## Risks

| Risk | Mitigation |
|---|---|
| Random-window leakage inflates results | Subject folds enforced in code and tested |
| NTU pretraining consumes weeks for no gain | Stretch only, 10-day box, ablation either way |
| 60 samples is coarse for STFT | Report resolution limits; compare with time-domain input |
| Class imbalance (few falls) | Weighted loss or balanced sampling; report both |
| UP-Fall labels disagree with the paper | Freeze the mapping here; document every merge |

## Definition of done

A committed script reproduces the subject-independent results and the ablation table,
and the phase is tagged `phase-3`.

## Handoff to Phase 4

Phase 4 consumes window-level class probabilities and the raw evidence (hip velocity,
posture, zone) needed by the confirmation rules. It does not retrain the model.
