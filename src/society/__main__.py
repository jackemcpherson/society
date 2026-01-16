"""Entry point for running Society as a module.

Allows running the game via `python -m society`.
"""

from society.cli.app import app

if __name__ == "__main__":
    app()
