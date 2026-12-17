#!/bin/sh
# Keep runtime logs clean from legacy invalid-escape SyntaxWarnings.
# The affected strings are legacy filename-template literals and are not
# interpreted as Python regex patterns at runtime.
export PYTHONWARNINGS="ignore::SyntaxWarning"
if command -v aria2c >/dev/null 2>&1; then
    aria2c --enable-rpc=true --rpc-listen-all=true --rpc-allow-origin-all=true --daemon=true 2>/dev/null || true
fi
exec python3 -m bot
