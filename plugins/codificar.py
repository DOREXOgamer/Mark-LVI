"""Base64, URL encode, hashes (MD5, SHA-1, SHA-256) e UUID."""

import base64
import hashlib
import uuid
from urllib.parse import quote, unquote

PLUGIN = {
    "name": "codificar",
    "description": (
        "Codifica/decodifica e calcula hashes: 'base64 de ...', 'decodifique este "
        "base64', 'sha256 do texto', 'url encode', 'gere um UUID', 'hash do arquivo "
        "C:/...'. Para senhas use gerador_senha."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "operacao": {"type": "STRING", "description": "base64 | base64_decode | url | url_decode | md5 | sha1 | sha256 | uuid | hash_arquivo"},
            "texto":    {"type": "STRING", "description": "O texto, ou o caminho do arquivo para hash_arquivo"},
        },
        "required": ["operacao"],
    },
}


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    op, t = (p.get("operacao") or "").lower(), p.get("texto") or ""
    try:
        if op == "base64":
            return base64.b64encode(t.encode()).decode()
        if op == "base64_decode":
            return base64.b64decode(t.encode() + b"=" * (-len(t) % 4)).decode("utf-8", "replace")
        if op == "url":
            return quote(t)
        if op == "url_decode":
            return unquote(t)
        if op in ("md5", "sha1", "sha256"):
            return f"{op}: {hashlib.new(op, t.encode()).hexdigest()}"
        if op == "uuid":
            return str(uuid.uuid4())
        if op == "hash_arquivo":
            h = hashlib.sha256()
            with open(t.strip().strip('"'), "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            return f"SHA-256: {h.hexdigest()}"
        return "Operação desconhecida."
    except Exception as e:
        return f"Não consegui: {e}"
