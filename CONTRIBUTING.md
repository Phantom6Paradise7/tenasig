# Contributing to tenasig

Thanks for helping! First-time contributors and students are very welcome.

## Getting started

1. Fork the repo and clone your fork.
2. `pip install -e ".[dev]"`
3. Create a branch: `git checkout -b my-change`
4. Make your change and add tests.
5. Check that `pytest` and `ruff check .` both pass.
6. Open a pull request that explains what you changed and why.

## Rules for new algorithms

- **Cite the method** in the module docstring (paper or standard).
- **Test against known answers**: hand-computed values, synthetic signals with known truth, or a public annotated database.
- **Validate inputs** and raise `ValueError` with a clear message.
- **Keep dependencies small**: NumPy and SciPy only in the core. Anything else goes in an optional extra.
- **Keep tests deterministic**: always seed random generators.

## Fixing a detector bug found on real data

Every change to the detector follows the same path, so the git history reads as
"found on real data, fixed, guarded by a test":

1. **Name the record.** Say which dataset, record and lead show the problem
   (e.g. PTB-XL 12305, lead aVR, PVC at 9.75 s), with a plot if you can.
2. **Add it as a fixture.** Put the record in `tests/data/` (PTB-XL records as `.npz`,
   see `tests/data/README.md` for the format and the CC BY 4.0 attribution) and add a
   test to `tests/test_regressions.py`.
3. **Check the test fails before your fix** (run it against `main`), and passes after.
   All existing fixtures must still pass.
4. **Cite the method** you use in the docstring or a comment.
5. **Report before/after numbers** in the pull request, from
   `examples/validate_mitbih.py` (all 44 records) and `examples/validate_ptbxl.py`
   (all 21,799 records, or at least the first 2,000 with `--limit 2000` while you
   iterate), and update VALIDATION.md and CHANGELOG.md. Report what got worse too.

One fix per pull request.

## Finding something to work on

See the [issues](https://github.com/yeab7505/tenasig/issues). Issues labelled
**good first issue** need no deep signal-processing background; issues labelled
**detector** are open problems found on real data. [ROADMAP.md](ROADMAP.md) has the
longer list. If you want to take one, comment on its issue so nobody else does the
same work.

## Code of conduct

Be kind and patient. Everyone here is learning.
