# data/

Dataset mount points. **Nothing in this directory is committed except this file.**

```
data/
  raw/          untouched downloads — UP-Fall, URFD, NTU skeletons, ...
  interim/      converted skeletons and normalised labels
  processed/    cached window tensors and split manifests
```

Every subdirectory is ignored by `.gitignore`. That is intentional and must not be
relaxed: dataset licences are research-only, and a public repository cannot redistribute
them.

## What goes where

| Path | Contents | Committed |
|---|---|---|
| `data/raw/<dataset>/` | exactly what the provider gave you | no |
| `data/interim/<dataset>/` | converted JSONL skeletons, cleaned labels | no |
| `data/processed/` | `(N, T, 17, C)` window tensors, `labels.csv`, split manifests | no |
| `results/` | frames JSONL, events, metrics, latency, figures | no |
| `models/` | checkpoints (`.pt`) | no |

## Getting the data

See [`docs/DATASETS.md`](../docs/DATASETS.md) for access instructions and licences.
Check what you already have:

```bash
python scripts/check_datasets.py
```

The script never downloads anything. It reports present / missing and prints the access
URL for each dataset.

## Rules

1. **Never commit** a clip, a frame, a skeleton archive or a label dump.
2. **Never** commit a checkpoint — `models/` is ignored and the README says so.
3. If a test needs data, generate it synthetically into `tests/fixtures/`. A real clip is
   never a test fixture.
4. If you move a dataset, update `docs/DATASETS.md` and the `PFD_DATA_ROOT` environment
   variable — not a hard-coded path in code.
