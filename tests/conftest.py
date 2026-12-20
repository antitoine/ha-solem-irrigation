"""Shared pytest fixtures for the SOLEM irrigation tests."""

import pathlib
import socket

import aioresponses.core
import pytest
from aiohttp import ClientResponse

# When the integration is installed in editable mode, Home Assistant's
# integration discovery walks a synthetic ``__editable__`` finder path that does
# not exist on disk, raising FileNotFoundError mid-config-flow. Swallow that one
# case so config-flow tests can enumerate integrations. (Same shim as upstream
# HACS integration test suites.)
_original_iterdir = pathlib.Path.iterdir


def _safe_iterdir(self):
    try:
        return _original_iterdir(self)
    except FileNotFoundError:
        return iter([])


pathlib.Path.iterdir = _safe_iterdir


# aioresponses 0.7.9 (its latest release) builds its fake `ClientResponse` with
# `writer=None`, and aiohttp 3.14 made `stream_writer` a required keyword-only
# argument that is then dereferenced on exactly that path. Give it a stub so the
# API tests keep working; drop this once aioresponses ships aiohttp 3.14 support.
# See https://github.com/pnuckowski/aioresponses/issues
class _StubStreamWriter:
    """Minimal stand-in for the writer aioresponses never has."""

    output_size = 0


class _MockedClientResponse(ClientResponse):
    """`ClientResponse` that tolerates aioresponses' argument set."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("stream_writer", _StubStreamWriter())
        super().__init__(*args, **kwargs)


aioresponses.core.ClientResponse = _MockedClientResponse


try:
    from pytest_socket import enable_socket, socket_allow_hosts
except ImportError:  # pragma: no cover - present via pytest-homeassistant

    def enable_socket():
        """No-op when pytest-socket is unavailable."""

    def socket_allow_hosts(*args, **kwargs):
        """No-op when pytest-socket is unavailable."""


# The real resolver, captured before pytest-homeassistant replaces it with one
# that refuses every host name ("DNS resolution disabled in tests").
# ``socket_allow_hosts`` below resolves the allowed names through it, so the
# live tests could not even start.
_REAL_GETADDRINFO = socket.getaddrinfo


@pytest.fixture(autouse=True)
def allow_socket_fixture(request):
    """Allow real sockets only for tests explicitly marked ``integration``."""
    if request.node.get_closest_marker("integration"):
        socket.getaddrinfo = _REAL_GETADDRINFO
        enable_socket()
        socket_allow_hosts(
            ["127.0.0.1", "localhost", "::1", "mysolem.com", "us.mysolem.com"],
            allow_unix_socket=True,
        )
