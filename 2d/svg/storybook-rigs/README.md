# SVG animal rigs

This browser runtime poses named SVG groups around artist-defined pivots. The renderer consumes an inline SVG, a motion name and elapsed seconds. Art, character names, scene placement, cameras and production timing belong to the consumer. This separates the reusable movement from the KidsMusicVideos school search. The existing Sketch upright animal rig uses a human skeleton. These profiles use animal-specific joints.

| data-rig | Required joints | Move cycle |
| --- | --- | --- |
| quadruped | body, head, tail, fore-near, fore-far, hind-near, hind-far | Alternating diagonal leg pairs |
| winged | body, head, tail, wing-near, wing-far | Paired flapping wings and body lift |
| serpent | body, head, segment-1, segment-2, segment-3 | A traveling bend from neck to tail |
| reptile | body, head, tail, fore-near, fore-far, hind-near, hind-far | Low, splayed steps and a lateral tail sweep |

Choose a profile by movement. A snake uses serpent. A gecko uses reptile. Segment groups form a nested chain, with segment-1 nearest the head. Wrap each moving part in a transform-free group with data-joint and data-pivot="x y" in its parent's coordinates. Put static drawing transforms inside that wrapper. Body contains the moving parts. Joint names are unique within one SVG. Place scene translation or mirroring above the body.

Load storybook-rigs.js as a classic script. Call StorybookRigs.bind(svg) once and hold the resulting controller. Call controller.pose("idle", seconds), controller.pose("move", seconds) or controller.pose("search", seconds) on your clock. reset() restores the drawn pose. Poses are deterministic and support frame-by-frame seeking. Movement cycles play in place; the caller supplies travel distance, direction, speed and object interaction. The SVGs also work as static illustrations.

Reuse check: the production pack uses cats, forest mammals, birds, snakes and low crawlers with different art and pivots. The runtime has no dependencies on Sketch, the workbook, project paths or any individual skin. Browser SVG is the supported target. PNGs and SVGs loaded through an img element are static.

For a renderer without a DOM, call `StorybookRigs.sample(rig, motion, elapsedSeconds, setJoint)`. The callback receives a joint name, rotation in degrees and optional x/y translations in SVG units. Omitted translations are zero. A joint can be set more than once in a pose, so retain its final transform. The cycle length in seconds is `1 / StorybookRigs.speeds[motion]`.

The KidsMusicVideos browser preview exercises all 16 skins across four profiles. Sketch imports the same poses at 24 samples per cycle, interpolates them on its native timeline and keeps each motion editable as a named clip. The six-shot before-school kitten storyboard exercises searching and walking through Sketch MCP, from cast selection to MP4.
