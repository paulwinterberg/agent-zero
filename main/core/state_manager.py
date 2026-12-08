"""Thread-safe game state stack.

Rules:
- The stack is only ever modified on the main thread.
- push/pop/pop_all/replace can be called from any thread. On the main
  thread they run immediately; from other threads they are queued and
  applied at the start of the next update().
- update() and draw() touch pygame, so they must run on the main thread.
- get_state() can be called from any thread.
"""
import queue
import threading

import pygame
import core.renderer as renderer
from core import hints

from states.game_state import GameState

_stack: list[GameState] = []
_lock = threading.RLock()
_pending: queue.SimpleQueue = queue.SimpleQueue()
_main_thread = threading.main_thread()


# ---------------------------------------------------------------- helpers

def _on_main_thread() -> bool:
    return threading.current_thread() is _main_thread


def _require_main_thread(name: str) -> None:
    if not _on_main_thread():
        raise RuntimeError(f"{name}() must be called from the main thread")


def _dispatch(fn, *args) -> None:
    """Run fn now if on the main thread, otherwise queue it."""
    if _on_main_thread():
        fn(*args)
    else:
        _pending.put((fn, args))


def _exit(state) -> None:
    if hasattr(state, "exit"):
        state.exit()


# ------------------------------------------------- mutations (main thread)

def _push(state: GameState) -> None:
    with _lock:
        _stack.append(state)


def _pop() -> None:
    with _lock:
        if not _stack:
            return
        state = _stack.pop()
    _exit(state)


def _pop_all() -> None:
    with _lock:
        states = list(reversed(_stack))  # exit top-most first
        _stack.clear()
    for state in states:
        _exit(state)


def _replace(state: GameState) -> None:
    # Swap in one locked step so readers never see an empty stack.
    with _lock:
        old = _stack.pop() if _stack else None
        _stack.append(state)
    if old is not None:
        _exit(old)


# ------------------------------------------------------------- public API

def push(state: GameState) -> None:
    _dispatch(_push, state)


def pop() -> None:
    _dispatch(_pop)


def pop_all() -> None:
    _dispatch(_pop_all)


def replace(state: GameState) -> None:
    _dispatch(_replace, state)


def get_state() -> GameState | None:
    """Return the top state, or None if the stack is empty. Any thread."""
    with _lock:
        return _stack[-1] if _stack else None


def process_pending() -> None:
    """Apply state changes queued by other threads. Main thread only."""
    _require_main_thread("process_pending")
    while True:
        try:
            fn, args = _pending.get_nowait()
        except queue.Empty:
            break
        fn(*args)


def update(dt, events) -> None:
    _require_main_thread("update")
    process_pending()
    state = get_state()
    if state is not None:
        state.update(dt, events)


def draw(screen, dt) -> None:
    _require_main_thread("draw")
    with _lock:
        snapshot = list(_stack)
    for state in snapshot:
        state.draw(screen, dt)
    hints._draw(screen)
    renderer.render_ui()
    pygame.display.flip()