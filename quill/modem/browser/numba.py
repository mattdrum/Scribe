"""WASM packaging shim for the reference code's optional native JIT decorators."""
import sys

if sys.platform != "emscripten":
    raise ImportError("Use native Numba on this platform")


def njit(function=None, **options):
    if function is not None:
        return function
    def original_python_function(function):
        return function
    return original_python_function
