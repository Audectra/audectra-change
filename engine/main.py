"""The engine's entry: one subcommand per call, one module per subcommand.
Exit 0: done or passed; 1: a check failed or something waits for the user;
2: a usage or environment error, or an error the engine did not mean."""

import sys
import traceback

import cmd_check
import cmd_digest
import cmd_done
import cmd_log
import cmd_next
import cmd_status
from core import Stop

COMMANDS = {
    "check": cmd_check.run,
    "digest": cmd_digest.run,
    "done": cmd_done.run,
    "log": cmd_log.run,
    "next": cmd_next.run,
    "status": cmd_status.run,
}


def main(args):
    # The same bytes on every system: without UTF-8, a non-ASCII path git
    # prints comes out garbled on Windows, and CRLF would differ from LF.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", newline="\n")
    try:
        if not args or args[0] not in COMMANDS:
            given = f"unknown subcommand '{args[0]}'" if args else "no subcommand"
            raise Stop(f"{given}; usage: audectra-change <{'|'.join(sorted(COMMANDS))}> [...]")
        output, code = COMMANDS[args[0]](args[1:])
        for line in output:
            sys.stdout.write(f"{line}\n")
        return code
    except Stop as stop:
        sys.stderr.write(f"audectra-change: {stop}\n")
        return stop.code
    except Exception as error:
        # Not a stop the engine meant: show where, for whoever fixes it, and
        # never exit 1, which would read as a wait for the user.
        sys.stderr.write(f"audectra-change: {error}\n{traceback.format_exc()}")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
