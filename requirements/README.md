Install with extras from `pyproject.toml` (`pip install -e ".[visual,serve,dev]"`).
A stream that needs a dependency not listed there adds it to `requirements/<stream>.txt`
(e.g. `requirements/s3-experiments.txt`) instead of editing `pyproject.toml`, so streams
never conflict. The integration PR folds them into `pyproject.toml` at the end.
