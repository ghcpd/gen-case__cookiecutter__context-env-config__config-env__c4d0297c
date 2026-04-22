"""Jinja2 environment and extensions loading."""

from __future__ import annotations

import logging
from typing import Any

from jinja2 import Environment, StrictUndefined

from cookiecutter.exceptions import UnknownExtension

logger = logging.getLogger(__name__)

DEFAULT_EXTENSIONS = [
    'cookiecutter.extensions.JsonifyExtension',
    'cookiecutter.extensions.RandomStringExtension',
    'cookiecutter.extensions.SlugifyExtension',
    'cookiecutter.extensions.TimeExtension',
    'cookiecutter.extensions.UUIDExtension',
]


class ExtensionLoaderMixin:
    """Mixin providing sane loading of extensions specified in a given context.

    The context is being extracted from the keyword arguments before calling
    the next parent class in line of the child.
    """

    def __init__(self, *, context: dict[str, Any] | None = None, **kwargs: Any) -> None:
        """Initialize the Jinja2 Environment object while loading extensions.

        Does the following:

        1. Establishes default_extensions (currently just a Time feature)
        2. Reads extensions set in the cookiecutter.json _extensions key.
        3. Validates extension paths for correctness.
        4. Attempts to load the extensions. Provides useful error if fails.
        5. Registers any custom globals from the _jinja2_globals key.
        """
        context = context or {}

        user_extensions = self._read_extensions(context)
        for ext in user_extensions:
            if not self._is_valid_extension_path(ext):
                msg = f"Invalid extension path format: '{ext}'"
                raise UnknownExtension(msg)

        extensions = list(DEFAULT_EXTENSIONS) + user_extensions
        self._loaded_user_extensions = list(user_extensions)

        try:
            super().__init__(extensions=extensions, **kwargs)  # type: ignore[call-arg]
        except ModuleNotFoundError as err:
            msg = f'Unable to load extension: {err}'
            raise UnknownExtension(msg) from err

        # Register custom globals from context after environment is initialized
        user_globals = self._read_globals(context)
        if user_globals:
            self.globals.update(user_globals)  # type: ignore[attr-defined]
            logger.debug('Registered %d custom globals from context', len(user_globals))

    @staticmethod
    def _is_valid_extension_path(extension: str) -> bool:
        """Check that an extension path is a valid dotted Python import path.

        :param extension: The extension path string to validate.
        :return: True if the path is a valid Python import path.
        """
        if not extension or not isinstance(extension, str):
            return False
        parts = extension.split('.')
        return all(part.isidentifier() for part in parts)

    @property
    def loaded_user_extensions(self) -> list[str]:
        """Return the list of user-specified extensions that were loaded."""
        return list(self._loaded_user_extensions)

    def _read_extensions(self, context: dict[str, Any]) -> list[str]:
        """Return list of extensions as str to be passed on to the Jinja2 env.

        If context does not contain the relevant info, return an empty
        list instead.
        """
        try:
            extensions = context['cookiecutter']['_extensions']
        except KeyError:
            return []
        else:
            return [str(ext) for ext in extensions]

    def _read_globals(self, context: dict[str, Any]) -> dict[str, Any]:
        """Return dict of globals to register in the Jinja2 environment.

        Reads from the ``_jinja2_globals`` key in the cookiecutter context.
        Each key-value pair becomes a global variable available in all templates
        without needing the ``cookiecutter.`` prefix.

        If context does not contain the relevant info, return an empty
        dict instead.
        """
        try:
            globals_dict = context['cookiecutter']['_jinja2_globals']
        except KeyError:
            return {}
        else:
            if not isinstance(globals_dict, dict):
                logger.warning(
                    '_jinja2_globals must be a dict, got %s; ignoring',
                    type(globals_dict).__name__,
                )
                return {}
            return dict(globals_dict)


class StrictEnvironment(ExtensionLoaderMixin, Environment):
    """Create strict Jinja2 environment.

    Jinja2 environment will raise error on undefined variable in template-
    rendering context.

    Supports context-driven configuration of environment settings via
    special keys in the cookiecutter context:

    - ``_keep_trailing_newline``: Controls whether trailing newlines in
      templates are preserved (default: follows Jinja2 standard behavior).
    - ``_jinja2_env_vars``: Additional Jinja2 environment keyword arguments.
    - ``_jinja2_globals``: Global template variables.
    """

    def __init__(self, **kwargs: Any) -> None:
        """Set the standard Cookiecutter StrictEnvironment.

        Also loading extensions defined in cookiecutter.json's _extensions key.

        Reads environment configuration from the cookiecutter context, allowing
        template authors to control settings like ``keep_trailing_newline``
        directly in their ``cookiecutter.json``.
        """
        context = kwargs.get('context') or {}
        cc_ctx = context.get('cookiecutter', {})

        # Preserve trailing newlines by default (expected by editors/linters).
        # Allow context to override via _keep_trailing_newline.
        kwargs.setdefault('keep_trailing_newline', True)
        if '_keep_trailing_newline' in cc_ctx:
            kwargs['keep_trailing_newline'] = cc_ctx['_keep_trailing_newline']

        super().__init__(undefined=StrictUndefined, **kwargs)
