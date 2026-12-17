extends RefCounted
## Stateless XZ choreography for real-time or seekable offline capture.
## Supply unwrapped beat count (index + phase). +Z faces inward at yaw_offset 0.
## Apply to the parent pivot, leaving local squash and hop to BeatDance.
static func pose(beat:float, index:int, count:int, radius:float, beats_per_turn:=20.0, yaw_offset:=0.0) -> Transform3D:
    assert(count>0 and index>=0 and index<count)
    assert(radius>=0.0 and beats_per_turn!=0.0)
    var angle:=TAU*(float(index)/count+fposmod(beat/beats_per_turn,1.0))
    var radial:=Vector3(sin(angle),0,cos(angle))
    return Transform3D(Basis(Vector3.UP,angle+PI+yaw_offset),radial*radius)
