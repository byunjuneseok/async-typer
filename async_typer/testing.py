"""Testing helpers for async-typer applications."""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from typing import Any

from typer.testing import CliRunner


class AsyncCliRunner(CliRunner):
    """The AsyncCliRunner can be used as Typer's CliRunner, but can also be used inside a
    running event loop.
    """

    def invoke(self, *args: Any, **kwargs: Any) -> Any:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return super().invoke(*args, **kwargs)

        context = copy_context()
        with ThreadPoolExecutor(max_workers=1) as executor:
            return executor.submit(context.run, super().invoke, *args, **kwargs).result()
