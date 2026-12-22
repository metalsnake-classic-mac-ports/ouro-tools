#!/bin/sh
# Daily check that the tools from Homebrew are current - systemless above all:
# each release fixes its own Toolbox, and every fix there removes a difference
# that is systemless's, not the original's (so what is left is easier to trust).
#
#   brew-check.sh run    brew update, then list what is outdated: Homebrew's
#                        packages, and the systemless built here with its
#                        debugger socket (systemless/bin, build-emulators.sh)
#                        against the newest on crates.io; notes today's date
#   brew-check.sh due    prints "due" when the last run was not today
#   brew-check.sh hook   Claude Code SessionStart hook: a reminder in the
#                        context when due, only in sessions under the ports folder or
#                        the Atari ST ports folder next to it
#
# Upgrading is done after reading the list (brew upgrade; build-emulators.sh
# systemless), see README.md, "Keeping the tools current".
set -e
started_in=$PWD
self="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
cd "$(dirname "$0")"
STATE="${XDG_CACHE_HOME:-$HOME/.cache}/ouro-brew-check"
today=$(date +%Y-%m-%d)

case "${1:-}" in
run)
    brew update --quiet >/dev/null
    echo "Homebrew, outdated:"
    brew outdated --verbose | sed 's/^/  /'
    built=$(./systemless/bin/systemless --version 2>/dev/null | awk '{print $2}')
    newest=$(cargo search systemless --limit 1 2>/dev/null | sed -n 's/^systemless = "\([^"]*\)".*/\1/p')
    if [ -n "$built" ] && [ -n "$newest" ] && [ "$built" != "$newest" ]; then
        echo "systemless with debugger socket (systemless/bin): $built < $newest (build-emulators.sh systemless)"
    fi
    mkdir -p "$(dirname "$STATE")"
    echo "$today" > "$STATE"
    ;;
due)
    [ "$(cat "$STATE" 2>/dev/null)" = "$today" ] || echo due
    ;;
hook)
    case "${CLAUDE_PROJECT_DIR:-$started_in}/" in
    "$(cd .. && pwd)"/* | "$(cd ../.. && pwd)"/metalsnake-classic-atarist-ports/*) ;;
    *) exit 0 ;;
    esac
    [ -n "$("$self" due)" ] || exit 0
    printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"The daily Homebrew check is due (asked by the user 2026-12-20). Run %s run, upgrade what it lists (brew upgrade; for systemless also build-emulators.sh systemless), and tell the user in a line what changed - systemless updates matter: they remove differences that are its own, not the original game'"'"'s."}}\n' \
        "$self"
    ;;
*)
    echo "usage: brew-check.sh run|due|hook" >&2; exit 2
    ;;
esac
