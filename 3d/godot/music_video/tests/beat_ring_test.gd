extends SceneTree
const Ring=preload("../beat_ring.gd")
func _initialize() -> void:
    for setup in [[3,1.4,16.0],[8,4.2,-32.0]]:
        var count:int=setup[0]
        for i in count:
            var p:=Ring.pose(-.25,i,count,setup[1],setup[2])
            var q:=Ring.pose(-.25+setup[2],i,count,setup[1],setup[2])
            assert(abs(p.origin.length()-setup[1])<.0001)
            assert(p.origin.distance_to(q.origin)<.0001)
            assert(p.basis.z.dot(-p.origin.normalized())>.9999)
            var next:=Ring.pose(-.25,(i+1)%count,count,setup[1],setup[2])
            assert(abs(p.origin.distance_to(next.origin)-2*setup[1]*sin(PI/count))<.0001)
    print("RING_OK")
    quit()
