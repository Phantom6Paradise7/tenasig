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

## Finding something to work on

See [ROADMAP.md](ROADMAP.md). Items marked **good first issue** are a good place to start. If you want to take one, comment on its issue so nobody else does the same work.

## Code of conduct

Be kind and patient. Everyone here is learning.
