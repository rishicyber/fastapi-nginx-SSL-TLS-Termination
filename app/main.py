import socket
from fastapi import FastAPI, Request

app = FastAPI(title="SSL/TLS Termination")

@app.get("/")
def root(request: Request):
    return {
        "message": "Hello from FastAPI behind Nginx with HTTPS!",
        "topic": "SSL/TLS Termination",
        "handled_by": socket.gethostname(),
        "client_proto": request.headers.get("x-forwarded-proto", "unknown"),
        "note": "You are accessing this securely via HTTPS (terminated at Nginx)",
    }


@app.get("/health")
def health():
    return {"status": "ok", "handled_by": socket.gethostname()}