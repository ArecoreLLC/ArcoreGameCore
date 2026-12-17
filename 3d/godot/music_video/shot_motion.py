"""Offline motion QA for a single shot. Input is an array of decoded byte frames."""
import numpy as np

def alternating_motion(frames, threshold=1.05, floor=1.0):
    """Return (flag, ratio). Pass an optional crop by slicing before calling."""
    z = np.asarray(frames, dtype=np.float32)
    if z.ndim not in (3,4) or not z.size:
        raise ValueError("Expected nonempty T x H x W or T x H x W x C frames")
    if len(z)<5:
        return False, 0.0
    axes=tuple(range(1,z.ndim))
    def distance(step):
        return float(np.median(np.abs(z[step:]-z[:-step]).mean(axis=axes)))
    motion=distance(1)
    ratio=motion/max(.1,distance(2))
    return motion>floor and ratio>threshold, ratio
