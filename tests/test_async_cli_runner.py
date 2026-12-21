from __future__ import annotations

import asyncio
from contextvars import ContextVar

import pytest
import typer

from async_typer import AsyncTyper, echo
from async_typer.testing import AsyncCliRunner

runner = AsyncCliRunner()


def test_invoke_from_sync_function() -> None:
    app = AsyncTyper()

    @app.command()
    async def greet(name: str = typer.Option("world")) -> None:
        echo(f"Hello {name}")

    result = runner.invoke(app, ["--name", "Ada"])

    assert result.exit_code == 0, result.output
    assert "Hello Ada" in result.output


def test_cli_input_is_forwarded_from_sync_function() -> None:
    app = AsyncTyper()

    @app.command()
    async def prompt_for_name() -> None:
        echo(f"Hello {typer.prompt('Name')}")

    result = runner.invoke(app, input="Ada\n")

    assert result.exit_code == 0, result.output
    assert "Hello Ada" in result.output


async def test_async_callback_and_lifecycle_handlers() -> None:
    app = AsyncTyper()
    events: list[str] = []
    event_loops: list[asyncio.AbstractEventLoop] = []

    @app.callback()
    async def callback() -> None:
        events.append("callback")

    async def startup() -> None:
        events.append("startup")
        event_loops.append(asyncio.get_running_loop())

    async def shutdown() -> None:
        events.append("shutdown")
        event_loops.append(asyncio.get_running_loop())

    app.add_event_handler("startup", startup)
    app.add_event_handler("shutdown", shutdown)

    @app.command()
    async def command() -> None:
        events.append("command")
        event_loops.append(asyncio.get_running_loop())

    result = runner.invoke(app, ["command"])

    assert result.exit_code == 0, result.output
    assert events == ["callback", "startup", "command", "shutdown"]
    assert event_loops[0] is event_loops[1] is event_loops[2]


async def test_context_variables_are_copied_to_worker_thread() -> None:
    request_id: ContextVar[str] = ContextVar("request_id", default="missing")
    request_id.set("from-caller")
    app = AsyncTyper()

    @app.command()
    async def command() -> None:
        echo(request_id.get())

    result = runner.invoke(app)

    assert result.exit_code == 0, result.output
    assert "from-caller" in result.output


async def test_exceptions_keep_cli_runner_behavior() -> None:
    app = AsyncTyper()

    @app.command()
    async def command() -> None:
        raise ValueError("command failed")

    result = runner.invoke(app)
    assert isinstance(result.exception, ValueError)

    with pytest.raises(ValueError, match="command failed"):
        runner.invoke(app, catch_exceptions=False)
