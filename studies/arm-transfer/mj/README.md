# MuJoCo reference implementation

We used CPython 3.12.16 on Linux, MuJoCo 3.3.7 and NumPy 2.3.5. A new MJCF model is built for each case. The arm uses position actuators with joint damping, hinge armature, vertical carriage gravity compensation, bounded effort and free contacts with the cube. The solver uses implicitfast, an elliptic friction cone and impratio 10. We sample after the step and refresh derived quantities before measurement. The release check looks for any finger contact with the cube.

Reproduce from this directory in an isolated Python environment.

```sh
python -m pip install numpy==2.3.5 mujoco==3.3.7
sha256sum -c frozen.sha256
python run.py repeat.csv
cmp out.csv repeat.csv
python ../extra_drivers.py
python extra_run.py extra-repeat.csv
cmp extra-out.csv extra-repeat.csv
```

Both grids matched byte for byte in local repeats. Stored poses are rounded. Other solver versions and platforms may differ.
