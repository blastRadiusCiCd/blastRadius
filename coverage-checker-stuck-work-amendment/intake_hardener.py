#!/usr/bin/env python3
"""Intake hardener for toolshop_backlog.py:enqueue (exact design point).

Imported at head of enqueue(record). Refuses before any append_job.
No actor/ownership prose.
"""
from coverage_checker_stuck_work_amendment import harden_enqueue

__all__ = ["harden_enqueue"]
