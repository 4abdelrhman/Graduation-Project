import numpy as np

from src.pose.kalman import JointFilter, smooth_sequence


def test_linear_motion():
    target = np.ones((120, 17, 3))
    target[:, :, 0] = np.arange(120)[:, None]
    noisy = target.copy()
    noisy[:, :, :2] += np.random.default_rng(7).normal(size=(120, 17, 2))
    out = smooth_sequence(noisy)
    assert np.mean(abs(out - target)) < np.mean(abs(noisy - target))


def test_prediction_expiry_and_reset():
    k = JointFilter(max_age=2)
    p = np.ones((17, 3))
    k.step(p)
    missing = p * 0
    assert k.step(missing)[0].tolist() == [1, 1, 0]
    assert k.step(missing)[0].tolist() == [1, 1, 0]
    assert not k.step(missing).any()
    k.step(p)
    k.reset()
    assert not k.step(missing).any()
    k.step(p)
    assert k.step(p * 2, dt=4)[0, 0] == 2
