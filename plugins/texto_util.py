"""Ferramentas de texto: contar, mudar caixa, tirar acentos, slug, inverter — sobre a área de transferência."""

import re
import unicodedata

PLUGIN = {
    "name": "texto_util",
    "description": (
        "Transforma texto, por padrão o que está na área de transferência, e copia o "
        "resultado de volta: 'conte as palavras do texto copiado', 'deixe em "
        "maiúsculas', 'tire os acentos', 'transforme em slug', 'primeira letra "
        "maiúscula', 'remova espaços extras', 'inverta'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "operacao": {"type": "STRING", "description": "contar | maiusculas | minusculas | titulo | sem_acentos | slug | espacos | inverter"},
            "texto":    {"type": "STRING", "description": "O texto; vazio = área de transferência"},
        },
        "required": ["operacao"],
    },
}


def sem_acentos(t: str) -> str:
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()


def transformar(op: str, t: str) -> str:
    return {
        "maiusculas": t.upper, "minusculas": t.lower, "titulo": t.title,
        "sem_acentos": lambda: sem_acentos(t),
        "slug": lambda: re.sub(r"[^a-z0-9]+", "-", sem_acentos(t).lower()).strip("-"),
        "espacos": lambda: re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", t)).strip(),
        "inverter": lambda: t[::-1],
    }[op]()


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    op = (p.get("operacao") or "").lower()
    texto = p.get("texto") or ""
    clip = None
    try:
        import pyperclip
        clip = pyperclip
    except Exception:
        pass
    if not texto and clip:
        texto = clip.paste() or ""
    if not texto:
        return "Não há texto: copie algo ou diga o texto."
    try:
        if op == "contar":
            palavras = len(re.findall(r"\w+", texto))
            linhas = texto.count("\n") + 1
            return (f"{palavras} palavras, {len(texto)} caracteres "
                    f"({len(texto.replace(' ', ''))} sem espaços), {linhas} linhas.")
        out = transformar(op, texto)
        if clip:
            clip.copy(out)
            return f"Pronto, texto transformado ({op}) e copiado. Começa com: {out[:80]}"
        return out[:2000]
    except KeyError:
        return "Operação desconhecida."
    except Exception as e:
        return f"Não consegui: {e}"
