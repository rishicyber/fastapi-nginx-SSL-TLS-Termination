# Day 3 – SSL/TLS Termination with Self-Signed Certificates

Nginx terminates HTTPS (port 443). FastAPI continues to run on plain HTTP inside the Docker network.  
Certificates are **generated automatically** when the Nginx image is built.

---

## What You Will Learn

- What is SSL/TLS and why we need it
- What are certificate files (`.pem`)
- How SSL/TLS Termination works
- Generating self-signed certificates automatically during Docker build
- Configuring Nginx for HTTPS
- Redirecting HTTP → HTTPS
- Passing the correct `X-Forwarded-Proto` header

---

## Beginner Explanation: What is happening in this project?

### 1. What is SSL / TLS?

- **SSL** (Secure Sockets Layer) and **TLS** (Transport Layer Security) are cryptographic protocols.
- They provide **encryption** between the browser and the server.
- When you see `https://` in the browser (with a lock icon), it means TLS is being used.
- TLS is the modern version of SSL. People still say "SSL certificate" even though we actually use TLS.

**Simple analogy:**
- HTTP = Sending a postcard (anyone can read it)
- HTTPS = Sending a letter in a locked box (only the receiver has the key)

### 2. Why do we need HTTPS?

Without HTTPS:
- Passwords, tokens, personal data can be stolen
- Attackers can modify the data in transit (Man-in-the-Middle attack)
- Browsers mark the site as "Not Secure"

### 3. What is SSL/TLS Termination?

In real-world architecture, we usually do **not** put SSL directly on the application (FastAPI).

Instead:
1. Browser talks to **Nginx** using HTTPS (encrypted)
2. Nginx **decrypts** the traffic (this is called **Termination**)
3. Nginx forwards the request to FastAPI using plain HTTP (inside the private Docker network)

```
Browser  ──HTTPS──►  Nginx  ──HTTP──►  FastAPI
              ▲
              │
     SSL Termination happens here
```

**Why is this better?**
- FastAPI doesn't need to handle encryption (less CPU usage)
- Certificate management is centralized in Nginx
- You can have multiple FastAPI instances behind one Nginx

### 4. What are the `.pem` files?

| File              | Full Name                  | Purpose                                      | Who has it?      |
|-------------------|----------------------------|----------------------------------------------|------------------|
| `fullchain.pem`   | Certificate (Public Key)   | Proves the identity of the server            | Everyone can see |
| `privkey.pem`     | Private Key                | Used to decrypt the data                     | **Only Nginx**   |

- `.pem` stands for **Privacy Enhanced Mail** (just a file format that stores cryptographic keys and certificates in text form).
- These two files together form a **key pair**.

**Self-signed certificate** means:
- We created the certificate ourselves (not issued by a trusted authority like Let's Encrypt or DigiCert).
- Browsers will show a warning ("Your connection is not private") because they don't trust us.
- This is perfectly fine for **local learning**.

---

## Architecture

```
┌───────────────────┐
│   Browser         │
│ https://localhost │
└────────┬──────────┘
         │ port 443 (HTTPS)   ← Encrypted
         ▼
┌──────────────────┐
│  Nginx Container │
│  SSL Termination │  ← Decrypts here using privkey.pem
│  (decrypts here) │
└────────┬─────────┘
         │ plain HTTP         ← Not encrypted (safe inside Docker network)
         │ (internal network)
         ▼
┌──────────────────┐
│ FastAPI Container│
│  listens :8000   │
│  (no SSL needed) │
└──────────────────┘
```

**HTTP (port 80)** automatically redirects to **HTTPS (port 443)**.

---

## Project Structure

```
day3-ssl-termination/
├── app/
│   ├── main.py
│   └── Dockerfile
├── nginx/
│   ├── Dockerfile          # ← Certificates are generated here during build
│   └── nginx.conf
├── docker-compose.yml
└── README.md
```

---

## Prerequisites

- Docker Engine 20+
- Docker Compose v2

---

## Quick Start

Just run:

```bash
cd day3-ssl-termination
docker compose up --build
```

Certificates are created automatically while building the Nginx image.  
No manual steps required.

Then open:

- https://localhost/
- https://localhost/health
- https://localhost/docs

> Your browser will show a warning because the certificate is **self-signed**.  
> This is expected. Click **Advanced → Proceed to localhost**.

---

## Test

```bash
# Should redirect to HTTPS
curl -I http://localhost/

# Expected output:
# HTTP/1.1 301 Moved Permanently
# Location: https://localhost/

# HTTPS request (ignore certificate warning with -k)
curl -k https://localhost/
curl -k https://localhost/health
```

---

## How Certificates Are Generated Automatically

Look at `nginx/Dockerfile`:

```dockerfile
FROM nginx:alpine

RUN apk add --no-cache openssl

RUN mkdir -p /etc/nginx/certs

# This command creates both files:
# - fullchain.pem  → the certificate (public)
# - privkey.pem    → the private key
RUN openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /etc/nginx/certs/privkey.pem \
    -out /etc/nginx/certs/fullchain.pem \
    -subj "/C=IN/ST=Maharashtra/L=Mumbai/O=Learning/OU=NginxFastAPI/CN=localhost"

COPY nginx.conf /etc/nginx/nginx.conf
```

Every time you run `docker compose up --build`, the certificates are freshly generated inside the image.

---

## Key Configuration Explained

### Nginx SSL Block

```nginx
server {
    listen 443 ssl;

    ssl_certificate     /etc/nginx/certs/fullchain.pem;   # Public certificate
    ssl_certificate_key /etc/nginx/certs/privkey.pem;     # Private key

    ssl_protocols       TLSv1.2 TLSv1.3;
    ...
}
```

- Nginx uses these two files to perform encryption/decryption.
- After decrypting, it forwards the request to FastAPI as normal HTTP.

### HTTP → HTTPS Redirect

```nginx
server {
    listen 80;
    return 301 https://$host$request_uri;
}
```

This forces everyone to use the secure version.

### Why do we send `X-Forwarded-Proto`?

```nginx
proxy_set_header X-Forwarded-Proto $scheme;
```

FastAPI receives the request over plain HTTP, so it thinks the original protocol was HTTP.  
By sending `X-Forwarded-Proto: https`, we tell FastAPI: "The client actually used HTTPS".

---

## Useful Commands

```bash
# Start (certificates generated during build)
docker compose up --build

# Start in background
docker compose up -d --build

# View logs
docker compose logs -f nginx

# Rebuild only Nginx (regenerate certificates)
docker compose build nginx --no-cache
docker compose up -d

# Stop
docker compose down
```

---

## Common Troubleshooting

| Problem                              | Solution                                                                 |
|--------------------------------------|--------------------------------------------------------------------------|
| Browser shows "Not Secure"           | Normal for self-signed certificates. Click Proceed.                      |
| `curl` fails with certificate error  | Use `curl -k` for local testing                                          |
| 502 Bad Gateway                      | FastAPI container not ready yet                                          |
| Port 443 already in use              | Change the host port mapping in `docker-compose.yml`                     |
| Redirect goes to `http://` instead of `https://` | Check the `return 301` line in `nginx.conf`                     |
| Want real certificates later         | Replace the `openssl` step with Let's Encrypt / Cloudflare Origin certs  |

---

## What Changed from Day 2?

| Feature              | Day 2                     | Day 3                              |
|----------------------|---------------------------|------------------------------------|
| Protocol             | HTTP only                 | HTTPS + HTTP redirect              |
| Port                 | 80                        | 80 + 443                           |
| Certificates         | None                      | Self-signed (auto-generated)       |
| SSL Termination      | No                        | Yes (at Nginx)                     |
| `X-Forwarded-Proto`  | http                      | https                              |

---

## Summary (Remember these points)

1. **HTTPS = HTTP + TLS encryption**
2. We use **Nginx** to handle encryption (SSL Termination)
3. FastAPI stays simple and speaks only HTTP
4. `.pem` files = Certificate + Private Key
5. Self-signed certificates are perfect for learning (browsers will warn you)

---

## Next Steps

This is **Day 3** of the Nginx + FastAPI learning series.

Reply with **"next"** or **"Day 4"** when you're ready for the next topic  
(**Rate Limiting**).

---

Happy learning!
