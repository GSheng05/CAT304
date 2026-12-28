#!/bin/sh
# Certificates for one Raspberry Pi and one Jetson: sh node-certs.sh NEW_FOLDER [DAYS]
# Creates NEW_FOLDER/pi and NEW_FOLDER/jetson. Copy each to its own device only.
# The signing key is deleted, so run this again to replace a lost Pi.
set -eu
umask 077
mkdir "$1" "$1/pi" "$1/jetson"
cd "$1"
days="${2:-365}"
cat > ca.cnf <<'C'
[req]
distinguished_name=dn
x509_extensions=ca
prompt=no
[dn]
CN=ClassGuard node link
[ca]
basicConstraints=critical,CA:true
keyUsage=critical,keyCertSign
subjectKeyIdentifier=hash
C
openssl req -new -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days "$days" \
    -config ca.cnf -keyout ca.key -out ca.crt 2>/dev/null
make() {  # folder, file name, certificate name, usage
    printf 'extendedKeyUsage=%s\nsubjectAltName=DNS:%s\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid\n' "$4" "$3" > ext
    openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes \
        -keyout "$1/$2.key" -out req -subj "/CN=$3" 2>/dev/null
    openssl x509 -req -in req -CA ca.crt -CAkey ca.key -CAcreateserial \
        -days "$days" -extfile ext -out "$1/$2.crt" 2>/dev/null
    cp ca.crt "$1/ca.crt"
}
make pi node classguard-node clientAuth
make jetson jetson classguard-jetson serverAuth
rm -f ca.key ca.srl ca.crt ca.cnf req ext
