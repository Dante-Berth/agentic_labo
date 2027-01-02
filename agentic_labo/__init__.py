"""A simulation laboratory for agent-based tumor models.

`domain`, `summaries` and `explore` are pure: data structures in, data structures out, no file
read, no process started, no environment variable consulted. `backend`, `results`, `study` and
`config` touch the world; `calib` is planned. See docs/ARCHITECTURE.md: the boundary is a rule.
"""

__version__ = "0.1.0"
