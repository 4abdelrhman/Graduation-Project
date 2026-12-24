"""17 independent constant-velocity filters. Time unit is one source frame."""

import numpy as np


class JointFilter:
    def __init__(self, max_age=30, process_noise=1e-4, measurement_noise=1e-2, enabled=True):
        self.max_age = max_age
        self.q = process_noise
        self.r = measurement_noise
        self.enabled = enabled
        if self.q < 0 or self.r <= 0 or max_age < 0:
            raise ValueError("Invalid Kalman noise or maximum age")
        self.reset()

    def reset(self):
        self.state = np.zeros((17, 4))
        self.p = np.tile(np.eye(4), (17, 1, 1))
        self.age = np.full(17, self.max_age + 1)

    def step(self, joints, dt=1):
        out = np.array(joints, dtype=float, copy=True)
        if out.shape != (17, 3) or dt < 1:
            raise ValueError("Expected (17,3) and a positive frame step")
        if not self.enabled:
            return out
        seen = out[:, 2] > 0
        self.age += dt
        active = self.age <= self.max_age + seen.astype(int)
        fresh = seen & ~active
        self.state[fresh, :2] = out[fresh, :2]
        self.state[fresh, 2:] = 0
        self.p[fresh] = np.eye(4) * self.r
        f = np.eye(4)
        f[0, 2] = f[1, 3] = dt
        g = np.vstack((np.eye(2) * dt**2 / 2, np.eye(2) * dt))
        self.state[active] = self.state[active] @ f.T
        self.p[active] = f @ self.p[active] @ f.T + self.q * (g @ g.T)
        mask = active & seen
        p = self.p[mask]
        gain = p[:, :, :2] @ np.linalg.inv(p[:, :2, :2] + self.r * np.eye(2))
        innovation = out[mask, :2] - self.state[mask, :2]
        self.state[mask] += np.einsum("ijk,ik->ij", gain, innovation)
        self.p[mask] = p - gain @ p[:, :2, :]
        self.age[seen] = 0
        out[:, :2] = 0
        out[active | fresh, :2] = self.state[active | fresh, :2]
        return out


def smooth_sequence(joints, **kwargs):
    tracker = JointFilter(**kwargs)
    return np.array([tracker.step(frame) for frame in joints]).reshape(-1, 17, 3)
