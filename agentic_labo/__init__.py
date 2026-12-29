"""A simulation laboratory for agent-based tumor models.

`domain`, `summaries` and `explore` are pure: data structures in, data structures out, no file
read, no process started, no environment variable consulted. `backend`, `results`, `calib` and
`config` touch the world. See docs/ARCHITECTURE.md; the boundary is not a preference.
"""

__version__ = "0.1.0"
