# Visual preview | Phase 2

Close any application using the webcam. Run from the same project root and virtual environment used for Phase 2.

```powershell
python scripts/run_video.py
python scripts/run_video.py --camera 1
```

Pass a video path or filename instead of `--camera` to replay a clip. Press Q or Esc in the preview to release the camera.

The preview shows the selected track, visible joints, processing rate and the temporary hip-drop heuristic. Keep both shoulders and hips visible. A red banner lasts three seconds after a candidate. Monitoring indicates that the required joints are visible. It says nothing about the person's safety. A lost track, low processing rate, camera motion, occlusion or fast sitting can cause errors. This is a local research demo. No remote alerts are sent.

The webcam thread replaces unprocessed frames with the latest input to limit lag. Frame indices count processed samples. Timestamps use elapsed capture time on a monotonic clock. The fps field is nominal camera metadata. Use timestamps for any timing calculations. The replay mode instead processes all frames at source timestamps and displays them at processing speed.

To check the banner without physical fall testing, replay the locally prepared labelled clip.

```powershell
python scripts/run_video.py data/raw/urfd/phase2/fall-01.avi
```

Webcam sessions record no camera images, videos or metadata unless `--save-json` is passed. With `--save-json`, each session writes frames.jsonl, quality.json and events.jsonl to a new results/live-* directory. Recorded videos save automatically to a stable per-video folder under results/videos, overwriting that video's previous metadata on reruns. Protect this metadata. The console prints demo events and summary statistics. Recorded-video tests also support `--headless`.
