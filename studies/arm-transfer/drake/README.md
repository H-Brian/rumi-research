# Drake contact sensitivity

We used the discrete SAP solver with hydroelastic contact and point fallback in Drake 1.60.0. The cube has a compliant contact surface with 2 MPa modulus and 10 mm resolution hint. The plate, floor and fingers use rigid surfaces. Dissipation is 8. The score checks cube and finger surface contact. All cube and finger pairs have hydroelastic geometry. Positions use the step endpoint, while discrete contact results can describe the preceding step. The model has hinge rotor inertias and passive joint damping. At each step we apply bounded position-error feedback and a gravity term for the 300 g vertical carriage.

## Reproduce

Run from this directory on Linux, using an isolated environment with CPython 3.12.16. Each run checks eight controls before scoring. Local repeats matched at recorded precision.

```sh
python -m pip install drake==1.60.0 numpy==2.5.5
sha256sum -c frozen.sha256
python arm.py repeat.csv
cmp out.csv repeat.csv
python ../extra_drivers.py
python extra_run.py extra-repeat.csv
cmp extra-out.csv extra-repeat.csv
```

## Additional tests after seeing the main results

Changing only the hydroelastic modulus is a sensitivity analysis. We retained the 2 MPa configuration throughout the main comparison. We tried 10 MPa first. The wide, centered 480 Hz control landed about 34 mm from the center, outside the 30 mm tolerance. The assertion stopped the run at control ID 4. We retain all five control records and exclude this setting. A later 0.5 MPa run passed all controls, placed 91/128 cubes and changed 32 decisions relative to 2 MPa. Substituting that result would leave 63/128 five-way disagreements. We have no hardware measurements for choosing a modulus.

```sh
python stiffness.py
python soft.py
sha256sum -c sensitivity.sha256
python soft_run.py soft-repeat.csv
cmp soft.csv soft-repeat.csv
# Expect an assertion at control 4. Check the partial file as well.
if python stiff_run.py stiff-repeat.csv --controls; then exit 1; fi
cmp stiff.csv stiff-repeat.csv
```

Run without Python optimization so control assertions remain enabled.
