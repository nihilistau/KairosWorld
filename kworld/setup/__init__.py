"""First-time setup: look at the computer, fetch an engine and a model, make the user's world.

    machine.py     what this computer has, what is missing, which model servers already answer
    installer.py   the engine and model: plan, download, check, unpack, write the model profile
    first_run.py   the user's own copy of a starter world, their name, their characters, their profile
    tutorials.py   the short lessons and who has seen which
    kits.json      the engines, models and links on offer

The catalogue, download and unpacking modules (net, hf, github, download, extract) are ported
from Kairos's setup centre and keep its rules: only named hosts, every file checked against its
published hash, downloads resume, and nothing runs that the user did not agree to.
"""
from kworld.setup.net import CatalogueError  # noqa: F401


class SetupError(ValueError):
    """Setup can't do that; the message is for the person."""
