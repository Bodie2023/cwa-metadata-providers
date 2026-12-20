"""Test stand-in for CWA's cps.logger: providers call logger.create()."""
import logging


def create(name=None):
    return logging.getLogger(name or "cps")
