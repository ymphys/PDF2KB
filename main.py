"""
Backward-compatible entry point for running the application via `python main.py`.
"""

from pdf2kb.interfaces.cli import main as cli_main


if __name__ == "__main__":
    raise SystemExit(cli_main())
