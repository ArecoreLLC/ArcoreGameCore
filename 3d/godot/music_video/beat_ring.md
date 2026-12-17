# Beat ring and shot review

## Reuse review before extraction

The baseline at GameCore 52b2e5d provides a music video recorder, beat clock and individual hop animation. The consumer at c78d98e plus working changes drives a separate fixed frame timeline. Its dance depends on terrain, four cast indices, a particular shore and a live player. Only the XZ formation sampler belongs here. It accepts continuous beats, dancer index and count, radius and beats per revolution. It returns a local pose for a parent pivot. The caller owns camera, vertical movement, character facing convention, song selection and the scene lifetime. A separate offline check takes decoded frames within one shot and detects sustained alternating movement. It has no game, codec or song dependencies.

The Windows slice uses Godot 4.7.2, GDScript, Python and NumPy. No private assets or recorded frames are required. Check a synthetic trio and an eight-person group with different tempos and radii. Radius and loop error should stay below 0.0001 metres. For motion checks compare alternating frames against a smooth pan and a still image. Variable tempo requires the caller to supply the accumulated beats. Flicker can resemble alternating motion and flagged shots need visual review. No other engine or platform has been tested.


## Integration

Copy beat_ring.gd alongside the recorder. Call pose with the clock's beat index plus phase for every frame. Use the returned basis for facing and add the origin to the stage center. Negative periods reverse direction. Apply BeatDance to the body below this pivot. Use beat_trim.py for same-song edits when a centered extraction would change beat phase. Cuts with no spare frames can only use their original start.

Import shot_motion.alternating_motion and pass a decoded array for each shot separately. This avoids treating cuts as animation faults. For dialogue review, run python cue_preview.py FRAMES CLIPS NEW.mp4 --fps 24. FRAMES contains continuous four-digit JPEGs starting at 0000 and audio.json, an array of [time in seconds, WAV basename without extension, volume in dB]. CLIPS supplies the WAVs. The utility needs FFmpeg and keeps playback, UI and audio bus policy in the game. The output uses the dry cues with a limiter and contains no live game mixer effects.

## Windows evidence

From the repository root, run python -B 3d/godot/music_video/tests/test_video_tools.py and run Godot 4.7.2 with --headless --path PROJECT --script ABSOLUTE_PATH_TO_tests/beat_ring_test.gd. Two Python tests passed and the engine printed RING_OK. The consumer rendered a 912-frame dialogue preview with sixteen cues. FFprobe reported 38.000 seconds for both streams. Two full-song edits used opposite ring directions. The original clock and hop script required no edits. No independent game or variable-tempo track was tested. The consumer supplies its own assets, beat data and actor selection.
