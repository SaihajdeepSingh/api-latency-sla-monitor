"""Responsibility (Phase 2): evaluate each rule against its endpoint's
telemetry and return a sorted list of ``Alert`` objects.

Each rule keeps its own state, independent of other rules on the same
endpoint. Nothing is evaluated in Phase 1.
"""
