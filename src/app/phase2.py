"""Tracking and pose for one video stream."""

import json
from dataclasses import replace
from time import perf_counter

import numpy as np

from src.common.types import FrameRecord, empty_joints
from src.pose.joint_map import mediapipe33_to_17
from src.pose.kalman import JointFilter
from src.pose.mediapipe_pose import PoseEstimator
from src.pose.overlay import Overlay
from src.pose.quality import Quality
from src.track.bytetrack_wrapper import Tracker


def records(frames, config, video_id, subject_id, folder, overlay=True, *, preview=None):
    start = perf_counter()
    opts = config["pose"]
    tracker = Tracker(config["detect"], config["track"])
    if opts["joints"] != 17:
        raise ValueError("Phase 2 requires 17 joints")
    raw, filtered = Quality(), Quality()
    contexts = {}
    movie = Overlay(folder / "skeleton_overlay.mp4") if overlay else None
    try:
        for frame in frames:
            i = frame.index
            filtered.frames += 1
            filtered.errors += int(frame.image is None)
            for tid, (_, model, previous) in list(contexts.items()):
                if i - previous > tracker.max_age + 1:
                    model.close()
                    del contexts[tid]
            detections = tracker.update(frame)
            base = FrameRecord(
                video_id,
                subject_id,
                i,
                frame.timestamp_s,
                frame.fps,
                0,
                "unknown",
                (0.0, 0.0, 0.0, 0.0),
                0.0,
                empty_joints(),
                False,
                frame.image is not None,
            )
            rows = []
            if not detections:
                rows.append(base)
                raw.add(base)
            for d in detections:
                tid = d.track_id
                if tracker.mode == "single":
                    if filtered.last_id not in (None, tid):
                        filtered.switches += 1
                    filtered.last_id = tid
                if tid not in contexts:
                    contexts[tid] = (
                        JointFilter(tracker.max_age, **opts["kalman"]),
                        PoseEstimator(opts),
                        i - 1,
                    )
                smoother, model, previous = contexts[tid]
                contexts[tid] = (smoother, model, i)
                landmarks = model.estimate(frame.image, d.bbox)
                pts = (
                    np.zeros((17, 3))
                    if landmarks is None
                    else mediapipe33_to_17(landmarks, opts["visibility_threshold"])
                )
                valid = bool(np.any(pts[:, 2] > 0))
                row = replace(
                    base,
                    track_id=tid,
                    role=d.role,
                    bbox=d.bbox,
                    bbox_conf=d.bbox_conf,
                    joints=pts.tolist(),
                    pose_valid=valid,
                )
                raw.add(row)
                rows.append(replace(row, joints=smoother.step(pts, i - previous).tolist()))
            if movie:
                movie.write(frame, rows)
            for row in rows:
                filtered.add(row)
                yield row
            if preview is not None and not preview(frame, rows):
                break
    finally:
        if movie:
            movie.close()
        for _, model, _ in contexts.values():
            model.close()
    if not filtered.frames or filtered.frames == filtered.errors:
        raise ValueError("No readable frames")
    before = raw.summary()["jitter"]
    after = filtered.summary()["jitter"]
    reduction = 100 * (1 - after / before) if before and after is not None else None
    coverage = max(filtered.counts.values(), default=0) / filtered.frames
    report = dict(
        video_id=video_id,
        frames=filtered.frames,
        records=filtered.rows,
        decode_errors=filtered.errors,
        no_track_frames=filtered.missing,
        processing_fps=filtered.frames / (perf_counter() - start),
        mode=tracker.mode,
        dominant_track_coverage=coverage,
        single_id_changes=filtered.switches if tracker.mode == "single" else None,
        jitter_before=before,
        jitter_after=after,
        jitter_reduction_pct=reduction,
        jitter_coordinates=filtered.n,
        coverage_pass=coverage >= 0.95 if tracker.mode == "single" else None,
        jitter_pass=reduction >= 30 if reduction is not None else None,
        pose_failure_rate=filtered.summary()["pose_failure_rate"],
        mean_visibility=filtered.summary()["mean_visibility"],
    )
    if folder is not None:
        (folder / "quality.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(json.dumps(report, indent=2))
