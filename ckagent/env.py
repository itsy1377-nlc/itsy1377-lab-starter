"""Read settings from a .env file and from environment variables.

Secrets (like API keys) live in .env or in a Codespaces secret, never in code.
Nothing in this file ever prints a secret's value.
"""
import os
from pathlib import Path

# Settings whose values are secret. We only ever show them masked.
SECRET_NAMES = ["LLM_API_KEY", "CK_PRACTICE_KEY"]

# Every setting the agent knows about, in the order we show them.
ALL_NAMES = ["LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL", "CK_API_BASE_URL", "CK_PRACTICE_KEY"]


class MissingSettingError(Exception):
    """Raised when a setting the agent needs is not set."""


def load_env(path=".env"):
    """Copy NAME=value lines from a .env file into the environment.

    Returns a list of the NAMES it set (never the values).
    A setting that is already in the environment wins. That way a
    Codespaces secret is not replaced by an old .env file.
    """
    # Set up
    env_file = Path(path)
    names = []
    if not env_file.exists():
        return names
    # Repeat for each item
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        # Decide: skip blank lines, comments, and lines with no "="
        if line == "" or line.startswith("#") or "=" not in line:
            continue
        # Convert: split at the first "=" only, because a value may contain "="
        name, value = line.split("=", 1)
        name = name.strip()
        # Remove spaces and any quotes around the value: KEY="abc" becomes abc
        value = value.strip().strip('"').strip("'")
        # Update: never replace a setting that is already there
        if name != "" and name not in os.environ:
            os.environ[name] = value
            names.append(name)
    # Return
    return names


def require_env(name):
    """Return a setting's value, or stop with a clear message if it is missing."""
    # Get input
    value = os.environ.get(name, "").strip()
    # Decide
    if value == "":
        # The message names the setting but never shows a value.
        raise MissingSettingError(
            f"The setting {name} is missing. Add it to your .env file "
            f"(copy .env.example to start) or add it as a Codespaces secret."
        )
    # Return
    return value


def mask(value):
    """Hide a secret. Keep only the last 4 characters, so you can tell keys apart."""
    if not value:
        return "(not set)"
    # Short values could be guessed from 4 characters, so hide all of them.
    if len(value) <= 8:
        return "****"
    return "****" + value[-4:]


def describe_settings():
    """Build a text list of the settings, with secrets masked. Safe to print."""
    # Set up
    lines = []
    # Repeat for each item
    for name in ALL_NAMES:
        value = os.environ.get(name, "")
        # Decide: secrets are masked, other settings are shown as they are
        if name in SECRET_NAMES:
            shown = mask(value)
        else:
            shown = value or "(not set)"
        lines.append(f"{name} = {shown}")
    # Return
    return "\n".join(lines)
