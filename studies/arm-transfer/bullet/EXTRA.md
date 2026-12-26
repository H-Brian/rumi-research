# Exploratory shoulder play and initial orientation

The two follow-ups use [extra.csv](../extra.csv) and reuse the original model after the first study revealed orientation-dependent errors. Only the two nonzero play scenarios change how the model transmits the shoulder target. The eight controls exercise the unmodified model. The angular play filter starts at the commanded initial shoulder angle. At every integration step it keeps the previous transmitted value inside the interval from the requested angle minus the half-width to the requested angle plus the half-width, clamping to the nearest boundary if needed. Other joint commands stay unchanged. This introduces path-dependent tracking error in the command. It is a sensitivity test for a possible source of mechanical error. No real drivetrain has been measured.

Use the same [environment](README.md). From this folder, run:

```sh
sha256sum -c frozen.sha256
python extra.py
python extra.py check-extra.csv
cmp extra-out.csv check-extra.csv
```

The first command to Python checks the published export. The second generates a fresh CSV at a new path and checks it. Both compare every overlapping zero-play setting to the original study's recorded fields, excluding row ID.

| Follow-up setting | Finished without feedback | Finished with feedback |
|---|---:|---:|
| Initial orientation 0° | 0/8 | 8/8 |
| Initial orientation 15° | 0/8 | 0/8 |
| No shoulder play | 3/7 | 7/7 |
| 0.25° half-width | 3/7 | 7/7 |
| 0.50° half-width | 0/7 | 3/7 |

The orientation test always targets 3 mm off center and varies rate, source shift and friction. The play test varies aim offset and holds orientation at zero. Separate the two sets when interpreting these counts. Every scored attempt passed the approach check.

Both runs passed all eight controls and matched all 40 overlapping observations from the original export, including the full zero-play sweep. We corrected the first export's CSV line separators and quoting without changing any field values. The rerun with the corrected writer produced identical bytes across all 82 rows.
