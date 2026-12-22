#!/bin/sh
# Temporary loopback test identities only. Never copy these to a school network.
set -eu
umask 077
mkdir "$1"
cd "$1"
openssl req -new -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 2 \
    -subj /CN=ClassGuardDemo -keyout ca.key -out ca.crt 2>/dev/null
for cn in server edge broker web; do
    case "$cn" in
      broker|web) printf 'extendedKeyUsage=serverAuth\nsubjectAltName=IP:127.0.0.1,DNS:localhost\n' > ext;;
      *) echo extendedKeyUsage=clientAuth > ext;;
    esac
    openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes \
        -keyout "$cn.key" -out req -subj "/CN=$cn" 2>/dev/null
    openssl x509 -req -in req -CA ca.crt -CAkey ca.key -CAcreateserial \
        -days 2 -extfile ext -out "$cn.crt" 2>/dev/null
done
rm ca.key ca.srl req ext
