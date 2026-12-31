# Can a cube fit through the same hole in three simulators?

A 40 mm cube fell through four sizes of square opening, in 64 matched positions at two physics step rates, using Bullet, MuJoCo, and Godot/Jolt. At 240 steps/s, they passed 32, 38, and 20 starts. At 480 steps/s, they passed 21, 37, and 20. Both sanity controls passed in every engine/rate. Jolt's unchanged total hid two changed verdicts. See [the full study and reproduction steps](../studies/passive-insertion/) and [interactive trajectories](https://rumirobotics.com/research/interactive/#insertion).

This is a passive contact test, not a robot controller comparison, and the contact/material defaults are not calibrated. It is evidence to test smaller time steps and aperture clearance before drawing stronger conclusions, not evidence that one engine is more realistic. No physical trial.
