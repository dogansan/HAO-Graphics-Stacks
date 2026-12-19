#!/usr/bin/env python3
"""Entry point for the Navi 23, Polaris and Vega 10 RenderBox source candidates.

The implementation shares the pinned X299 source checks and staging code with
stage_navi21_renderbox.py. Existing Navi 21 and RX 6800 XT behavior is kept.
"""

from stage_navi21_renderbox import main


if __name__ == '__main__':
    main()
