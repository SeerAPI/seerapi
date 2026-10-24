from collections.abc import Iterator
from contextlib import contextmanager
import importlib
import inspect
import os
from pathlib import Path
import pkgutil
from types import ModuleType
from typing import TypeVar

T = TypeVar('T')


def import_all_classes(package_name: str, base_class: type[T]) -> list[type[T]]:
    """Discover concrete subclasses in a module or package, without duplicates."""
    classes: list[type[T]] = []

    def discover(module: ModuleType) -> None:
        for attribute in vars(module).values():
            if (
                inspect.isclass(attribute)
                and issubclass(attribute, base_class)
                and not inspect.isabstract(attribute)
                and attribute not in classes
            ):
                classes.append(attribute)

        if not hasattr(module, '__path__'):
            return
        for info in pkgutil.iter_modules(module.__path__, module.__name__ + '.'):
            try:
                child = importlib.import_module(info.name)
            except ImportError:
                continue
            discover(child)

    discover(importlib.import_module(package_name))
    return classes


@contextmanager
def change_workdir(path: str | Path) -> Iterator[None]:
    """Restore the working directory even if parsing or writing fails."""
    previous = Path.cwd()
    try:
        os.chdir(path)
        yield
    finally:
        os.chdir(previous)
