# Animation

Part of the [[Home|SCRIBE 1.0 draft]]. [[3D]] [[Audio]] [[Opcodes]] [[Samples-Gallery]]

## Animation (A chunk, ancillary)

An `A` chunk holds a **timeline** and **tracks**. Nothing is rendered ahead of time and no
frames are sent: the receiver evaluates every track at the current time `t` and redraws. A
3-second animation is 408 bytes in SCRIBE, against 52,478 bytes as animated WebP.

| hex | op | args | meaning |
|---|---|---|---|
| 80 | OBJ | u id, P pivot | starts an animatable object (wrap it in PUSH/POP) |
| 81 | OBJ_END | | |
| 82 | TIMELINE | u duration (10 ms ticks), b fps, b loop | |
| 83 | TRACK | u obj, b prop, b ease, u n, n x (u dt ticks, s dvalue) | keys are delta-coded |

Properties: 0 tx, 1 ty (grid units); 2 rotation (1/1024 turn); 3 scale (1/256); 4 opacity
(0-255); 5 visible (0/1); 6, 7, 8 rx, ry, rz of the 3D content inside the object (see [[3D]]).
Ease: 0 linear, 1 step (hold), 2 smoothstep. The object's transform at time `t` is
`T(pivot + (tx,ty)) . R(rot) . S(scale) . T(-pivot)`. Before the first key a property holds
the first value; after the last key it holds the last value.

**Cycle flag.** If bit 7 of the ease byte is set, the track repeats after its last key with
period `t_last - t_first`. A spinning model or a radar sweep is two keys. Sequences (slides,
blinking, reveals) are `visible` tracks with step ease. An audio clip can start on a key of a
track (`START_KEY`, see [[Audio]]), which is how a picture is synced to a note.

### Examples (looping GIFs)

A GIF is how a wiki shows motion. The radar and
the models loop forever (cycle flag); the progress marks and the synced call sign run once
and hold on the last frame.

|  |  |
|---|---|
| ![anim_radar](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/anim_radar/anim_radar.gif)<br>**anim_radar**: PPI sweep (163 B) | ![anim_progress](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/anim_progress/anim_progress.gif)<br>**anim_progress**: Staged progress marks (249 B) |
| ![song_sync](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/song_sync/song_sync.gif)<br>**song_sync**: Original phrase, picture synced to the first note (196 B) | ![model_tree](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/model_tree/model_tree.gif)<br>**model_tree**: Rotating lathed tree (271 B) |
