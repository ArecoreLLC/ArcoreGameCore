# Solar system model

Import `solar-system.glb` as a single scene or instance a named planet individually. The file contains the Sun, Mercury through Neptune, and Saturn's rings. Scale the parent uniformly to preserve the diameter ratios. One model unit spans 3,189 km across a body. Earth's diameter is four units.

## Reuse review

The flight and portrait adapters originally created eight equal spheres in a private Godot world. The portable model carries the scaled meshes, body names, baked surface colors and ring geometry. Song timings, captions, lights and cameras belong to the consuming project. Surface colors are illustrative. The spheres use equatorial diameters, and the compact display positions are artistic. View-dependent atmospheres and moving cloud effects belong to the video renderer.

Planet dimensions follow the [NASA planetary fact sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/). The Sun uses the [NASA reference radius](https://science.nasa.gov/universe/glossary/) of 695,700 km. The eight planets share the size data used in the Eight Cool Planets production.

## Verification

The model was exported from the revised Eight Cool Planets scene on Windows with Godot 4.7.2, based on KidsMusicVideos revision 2877842. An empty Godot project loaded the GLB through GLTFDocument. All eight named surface meshes had embedded textures and the expected diameters within 0.0001 units at parent scales 1 and 0.25. The check also confirmed the Sun diameter and Saturn ring mesh. Other engine imports are untested.
