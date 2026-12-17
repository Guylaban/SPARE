# Microduck supplementary entry: source and licence

The descriptors and tables in this folder were computed by the SPARE toolkit from
Pollen Robotics' **Microduck Emotions** dataset:

- Source: https://huggingface.co/datasets/pollen-robotics/microduck-emotions
- Revision: `b9b49d9fa06c73b7a1948f2bf7a31f5ad0e42e67`
- Licence of the source: Apache License 2.0 (https://www.apache.org/licenses/LICENSE-2.0)
- Content of the source: 14 emotional animations of the Microduck robot, rendered in
  the MuJoCo physics simulation with the robot's sound, each with its commanded
  head and body keyframes.

`stimuli/<clip>.mp4` are the 14 renders of the source, unmodified (their sha256 are
in `manifest.csv`), redistributed under the Apache License 2.0, whose text is in
`LICENSE-APACHE-2.0`. The sounds and keyframe files are not redistributed;
`code/build_microduck_entry.py` fetches the pinned revision and rebuilds this folder.
`commanded/<clip>.csv` holds the source keyframes resampled to the video frames.
The derived tables in this folder are released with the rest of SPARE's data.
