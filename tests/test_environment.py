"""Collection of tests around loading extensions."""

import pytest

from cookiecutter.environment import StrictEnvironment
from cookiecutter.exceptions import UnknownExtension


def test_env_should_raise_for_unknown_extension() -> None:
    """Test should raise if extension not installed in system."""
    context = {'cookiecutter': {'_extensions': ['foobar']}}

    with pytest.raises(UnknownExtension) as err:
        StrictEnvironment(context=context, keep_trailing_newline=True)

    assert 'Unable to load extension: ' in str(err.value)


def test_env_should_come_with_default_extensions() -> None:
    """Verify default extensions loaded with StrictEnvironment."""
    env = StrictEnvironment(keep_trailing_newline=True)
    assert 'cookiecutter.extensions.JsonifyExtension' in env.extensions
    assert 'cookiecutter.extensions.RandomStringExtension' in env.extensions
    assert 'cookiecutter.extensions.SlugifyExtension' in env.extensions
    assert 'cookiecutter.extensions.TimeExtension' in env.extensions
    assert 'cookiecutter.extensions.UUIDExtension' in env.extensions


def test_env_should_keep_trailing_newline_by_default() -> None:
    """Verify historical trailing-newline preservation remains the default."""
    env = StrictEnvironment()

    assert env.keep_trailing_newline is True


def test_env_should_allow_context_to_disable_trailing_newline() -> None:
    """Verify context can still opt back into Jinja's default stripping behavior."""
    env = StrictEnvironment(context={'cookiecutter': {'_keep_trailing_newline': False}})

    assert env.keep_trailing_newline is False
