"""Choose an in-shot source frame that keeps the destination's musical phase."""
from math import isfinite

def beat_trim(first, available, length, destination, fps, bpm):
    """Frames are integers. Both timelines refer to the same constant-tempo master."""
    if not 0 < length <= available or not (isfinite(fps) and isfinite(bpm) and min(fps,bpm)>0):
        raise ValueError("Expected a positive tempo, frame rate and fitting clip")
    center = first + (available-length)//2
    period = fps*60/bpm
    def score(frame):
        delta = frame-destination
        error = abs(delta-round(delta/period)*period)
        return max(0,error-.5), abs(center-frame), error
    return min(range(first,first+available-length+1),key=score)
