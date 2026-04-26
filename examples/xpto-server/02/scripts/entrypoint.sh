#!/bin/sh
set -eu

echo "» iniciando xpto-server na porta ${PORT:-9000}"

## ── exemplo: servidor HTTP com Python ──────────────────────────────────────
## troque esse bloco pelo seu script/programa real
#
#if command -v python3 >/dev/null 2>&1; then
#    exec python3 -m http.server "${PORT:-9000}" --directory /opt/sdk/bin
#elif command -v python >/dev/null 2>&1; then
#    exec python -m SimpleHTTPServer "${PORT:-9000}"
#else
#    echo "erro: python não encontrado" >&2
#    exit 1
#fi

# ── exemplo: loop em shell  ─-------───────-─────────────────────────────────
while true; do
    echo OK
    sleep 2
done

echo FIM

exit 0
