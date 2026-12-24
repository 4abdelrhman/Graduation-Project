# Phase 2 | Person tracking and pose estimation

The video CLI produces the input for Phase 3. It also supports a separate, temporary console demonstration. This phase has no trained fall classifier, confirmed incidents, remote alerts or medical interpretation.

## Windows and PyCharm

Open the directory containing `pyproject.toml`. Under Settings → Python Interpreter, create a fresh 64-bit Python 3.11 or 3.12 virtual environment. Use the project root as the working directory. In its Terminal check `python -V` and `python -m pip -V`. The second command should point at the selected environment.

```powershell
python -m pip install --upgrade pip
python -m pip install -c constraints.txt torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -c constraints.txt -e ".[dev,vision]"
python -m pip check
python -m pytest -q
```

The CPU wheel pair and `constraints.txt` reproduce the validated environment: MediaPipe 0.10.21, NumPy 1.26.4, OpenCV 4.11.0.86, Ultralytics 8.3.203 and PyTorch 2.6.0. Always install with `-c constraints.txt` and do not install these packages individually or with `--upgrade`: MediaPipe 1.x removed the Solutions Pose API, and newer NumPy/OpenCV versions break this stack. An existing compatible GPU installation can be used only if its versions match the pins. Use a fresh 64-bit Python 3.11 or 3.12 environment to avoid mixing OpenCV versions. If a local environment already has mismatched versions, recreate it or reinstall the pinned packages with the commands above. The first YOLO call needs Internet access or an existing trusted `yolov8n.pt` at the root.

### Run your own video

Put a local video at `data/raw/demo.mp4` and select **Phase 2 - local video** from PyCharm's Run menu, or run the first command below. Run the second command to check the temporary rule.

```powershell
python -m src.app.pipeline --video data/raw/demo.mp4 --out results/demo/frames.jsonl
python scripts/walking_skeleton.py results/demo/frames.jsonl
```

Each run overwrites the frames, quality report and overlay in the selected folder. Give every clip its own folder. Demo events append on repeated runs. Use `--no-overlay` to avoid saving identifiable imagery. Use `--max-frames 60` for a quick check. Phase 1 is available via `--detect-only`. The original live-camera script remains detection-only.

| Local file | What to inspect |
| --- | --- |
| frames.jsonl | Frame indices, IDs, original pixel coordinates and visibility |
| skeleton_overlay.mp4 | Alignment of shoulders, hips, knees and ankles during motion |
| quality.json | Failure rate, ID changes, coverage, mean visibility, jitter and CPU or GPU throughput |
| events.jsonl | Local demo candidates only. Empty when none fire |

### Repeat the labelled checks

For three private, distinct clips with a single person, use a known fall, normal activity and a separate held-out clip. Run in single mode.

```powershell
python scripts/check_phase2.py --fall data/raw/fall.mp4 --adl data/raw/normal.mp4 --held-out data/raw/held.mp4
```

The checker creates a new timestamped folder under `results` with a summary and separate outputs per clip. Exit 0 means the listed checks passed, 1 means a measured check failed, and 2 indicates invalid arguments or a pipeline error. Review the overlay even when automated checks pass.

For a non-commercial academic demonstration using [UR Fall Detection Dataset](https://fenix.ur.edu.pl/~mkepski/ds/uf.html), review the source terms (CC BY-NC-SA 4.0) before using the optional download. Archives and converted videos stay under `data/raw/urfd/phase2`. Omit `--download` for already downloaded official ZIPs. Omit `--run` for preparation only.

```powershell
python scripts/prepare_urfd.py --download --run
```

The helper checks the archives against known SHA-256 hashes and converts the ordered RGB PNGs to FFV1 AVI at a nominal 30 fps. Times use the replay rate, not the sensor CSV timestamps. Kwolek B, Kepski M (2014). Human fall detection on embedded platform using depth maps and wireless accelerometer. Computer Methods and Programs in Biomedicine 117(3), 489–501. Keep these exploratory clips separate from untouched Phase 7 evaluations.

## Implementation and interpretation

1. One persistent YOLOv8n / ByteTrack session runs per video. The 0.10 tracking cutoff keeps low-score associations available to ByteTrack. The Phase 1 detector retains 0.40. Single mode selects the strongest track each frame. A change of selected ID is counted. In multi mode each ID gets independent pose and filter state, with role unknown. A tracker number is temporary. Single mode assumes a resident. Neither mode authenticates a resident.
2. Each box receives a clipped 12% margin before BGR to RGB conversion. MediaPipe returns 33 landmarks, projected into the original image. The frozen mapping in configs/joints.yaml selects COCO 17. Below 0.30 visibility, the row remains with confidence zero.
3. Each joint has a constant-velocity Kalman state [x, y, vx, vy]. The time step is measured in frames. Predictions on short pose gaps carry zero confidence. A pose with no visible joint is invalid. A missing detection emits ID 0, role unknown, with a zero skeleton. Failed decoding additionally sets frame_ok false. Expired tracks are never stitched together. Phase 3 must separate videos and IDs, ignore ID 0, respect confidence and handle gaps.
4. Coverage divides the dominant ID count by all input frames, including empty scenes. Failure rate is the fraction of invalid rows, including missing-track placeholders. Visibility averages all 17 confidences. Jitter is the mean absolute second difference in pixels over matched visible coordinates from three consecutive frames of the same track. Missing evidence is reported as null. Smoothing can also attenuate real motion.
5. The temporary rule keeps two seconds per ID. It measures rapid downward hip motion within half a second relative to the largest box height in that window. A drop above 25% emits a candidate, with torso tilt from vertical and a two-second cooldown. Shoulders and hips must be measured. The temporary candidate format is separate from the frozen confirmed/rejected EventRecord. No outcome is invented. Never import this script into production.

## GitHub handoff

Use a clean checkout of your real repository containing the Phase 1 baseline. Create the branch from the reviewed Phase 1 commit. Copy the project contents including hidden .github and .run folders or apply the supplied patch once. Preserve the checkout's .git folder. Review the diff before pushing.

```powershell
git status
git switch -c phase/2-tracking-pose
# Apply the patch here if using the patch route
git apply --check ../Phase2.patch
git apply ../Phase2.patch
python -m pytest -q
ruff check .
ruff format --check .
git add -A
git diff --cached --check
git diff --cached --stat
git commit -m "feat: track people and export filtered COCO poses with Phase 2 checks"
git push -u origin phase/2-tracking-pose
```

Skip the two git apply commands when copying files. If the branch exists, switch to it instead of creating it. Keep videos, derived skeletons, environments, credentials, weights and results out of the commit. Open a PR to main with aggregate evidence. Run the optional vision workflow manually. Tag phase-2 only after review, CI and acceptance. The supplied ZIP contains no Git history or remote credentials.

## Local validation evidence

Replay on Linux, Python 3.12, PyTorch 2.6.0 CPU, Ultralytics 8.3.203, MediaPipe 0.10.21, NumPy 1.26.4 and OpenCV 4.11.0. Windows and the PyCharm UI were not exercised here. Numbers below use complete camera 0 clips, single mode, no trimming. All 670 rows validated against the frame schema. All 670 overlay frames decoded. Spot checks covered standing, bending, crouching and floor poses.

| URFD clip | Frames | Dominant ID | ID changes | Invalid poses | Mean visibility | Raw jitter | Filtered | Reduction | Candidates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fall-01 | 160 | 69.38% | 2 | 27.50% | 0.688 | 1.963 | 0.585 | 70.20% | 1 |
| adl-01 | 150 | 94.00% | 0 | 6.00% | 0.801 | 2.272 | 0.660 | 70.93% | 0 |
| adl-02 | 180 | 74.44% | 0 | 25.56% | 0.688 | 2.245 | 0.714 | 68.18% | 0 |
| adl-03 | 180 | 100.00% | 0 | 0.56% | 0.819 | 2.115 | 0.587 | 72.23% | 0 |

The three-clip preset uses fall-01 for the fall demo, adl-03 for the single-person coverage and ADL demo, and adl-02 for held-out smoothing. Kalman parameters stayed at their original defaults. The additional adl-01 starts with an empty scene. Both adl-01 and adl-02 include entry frames with no track. Only adl-03 passed the 95% coverage target. The tracked person in fall-01 temporarily disappears from detection near the floor. A new ID after reacquisition cannot safely be assumed to represent the same individual.

The initial hip-drop heuristic fired during slow bending. After inspecting the development clips we added a rapid-descent condition and normalized by recent box height. Treat these as engineering checks, not estimates of fall detection accuracy. Reserve new subjects and clips for final evaluation. The provisional log on the fall clip was

```text
[DEMO] Possible fall | fall-01 | ID 1 | 3.37s | drop=0.26 | angle=35.0 deg
```

Review missed floor poses before relying on post-impact motion. The demo timestamp is relative to video start. It does not measure end-to-end alert latency.

The 64 local pytest tests passed. Ruff lint and format checks passed. The reproducibility script ran with cached official ZIPs and all five checks passed. Sequential CPU throughput including initialization and file output was 9.91 fps on fall-01, 12.47 on adl-03 and 13.61 on adl-02. This is below 30 fps. Detailed aggregate output is in [phase2-check.json](phase2-check.json).
