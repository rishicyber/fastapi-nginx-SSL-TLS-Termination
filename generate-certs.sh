#!/bin/bash
# Generate self-signed certificates for local development

CERT_DIR="./nginx/certs"
mkdir -p "$CERT_DIR"

openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout "$CERT_DIR/privkey.pem" \
  -out "$CERT_DIR/fullchain.pem" \
  -subj "/C=IN/ST=Maharashtra/L=Mumbai/O=Learning/OU=NginxFastAPI/CN=localhost"

echo "Certificates generated successfully in $CERT_DIR"
ls -la "$CERT_DIR"