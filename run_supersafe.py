"""Entry point for the packaged EXE (GUI with no arguments, CLI with arguments)."""
import sys


def _attach_console() -> None:
    """A windowed EXE has no console; attach to the one it was started from."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        if ctypes.windll.kernel32.AttachConsole(-1):  # ATTACH_PARENT_PROCESS
            sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace")
            sys.stderr = sys.stdout
    except Exception:  # noqa: BLE001
        pass


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    if len(sys.argv) > 1:
        if sys.stdout is None:
            _attach_console()
        if sys.stdout is None:  # no console to attach to: discard output instead of crashing
            import os
            sys.stdout = sys.stderr = open(os.devnull, "w")
        from supersafe.cli import main as cli_main
        sys.exit(cli_main())
    from supersafe.gui import main as gui_main
    gui_main()
