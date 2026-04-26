#!/bin/bash
set -eu

NAME=$(grep NAME /etc/sdk/config | sed 's/.*=\s*\([^\t ]*\)\s*/\1/')
VERSION=$(grep VERSION /etc/sdk/config | sed 's/.*=\s*\([^\t ]*\)\s*/\1/')

echo "» iniciando xpto-server na porta ${PORT:-9000}"

while true; do
    echo Eu sou um servidor modificado ...
    echo $NAME-$VERSION
    sleep 2
done

echo FIM

exit 0
