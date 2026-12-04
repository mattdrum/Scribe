"""Render locally generated vector art inside the current drawing transform."""
from functools import lru_cache


@lru_cache(maxsize=128)
def compile_art(svg):
    from ..svgio import compile_svg
    return compile_svg(svg)


def place(renderer, state, svg, matrix):
    from ..render import mul
    palette = renderer.slots
    renderer.slots = dict(palette)
    substate = dict(state, m=mul(state["m"],matrix))
    try:
        for chunk in compile_art(svg):
            if chunk.type == "H":
                for op in chunk.ops:
                    renderer.palette_op(op)
            elif chunk.type == "D":
                renderer.exec_ops(chunk.ops,substate)
    finally:
        renderer.slots = palette
