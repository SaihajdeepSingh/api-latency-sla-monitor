"""Responsibility (Phase 2): read the telemetry CSV and rules JSON from disk
and convert them into the models in ``models.py``.

Numbers are parsed straight from text into ``Decimal`` (never via float).
Each loader calls ``validation.py`` and raises a clear error on bad input.
"""
