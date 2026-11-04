"""Gera senhas e frases-senha fortes com o módulo secrets e copia para a área de transferência."""

import secrets
import string

PLUGIN = {
    "name": "gerador_senha",
    "description": (
        "Gera uma senha forte ('gere uma senha', 'crie uma senha de 20 caracteres', "
        "'frase-senha'). A senha é copiada para a área de transferência e NÃO deve "
        "ser lida em voz alta — diga só que foi copiada."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "tamanho":  {"type": "NUMBER", "description": "Número de caracteres (8-128). Padrão 20."},
            "tipo":     {"type": "STRING", "description": "senha | frase | pin. Padrão senha."},
            "simbolos": {"type": "BOOLEAN", "description": "Incluir símbolos. Padrão sim."},
        },
        "required": [],
    },
}

_WORDS = ("abacate banana cadeira dente escada fogueira girafa harpa iogurte janela laranja "
          "martelo navio orvalho pipoca queijo rodovia sapato tomate uva vulcao xadrez zebra "
          "anel bolha cometa dragao estrela farol gelo horta ilha jardim lua mapa neve ostra "
          "planeta quintal rio sol trem urso vento caju pera mel lago").split()


def gerar(tamanho: int = 20, tipo: str = "senha", simbolos: bool = True) -> str:
    if tipo == "pin":
        return "".join(secrets.choice(string.digits) for _ in range(max(4, min(tamanho, 12))))
    if tipo == "frase":
        words = [secrets.choice(_WORDS) for _ in range(max(4, min(tamanho // 4, 10)))]
        return "-".join(words) + str(secrets.randbelow(100))
    tamanho = max(8, min(int(tamanho), 128))
    pools = [string.ascii_lowercase, string.ascii_uppercase, string.digits]
    if simbolos:
        pools.append("!@#$%&*-_=+?")
    while True:
        pwd = "".join(secrets.choice("".join(pools)) for _ in range(tamanho))
        if all(any(c in pool for c in pwd) for pool in pools):
            return pwd


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    try:
        pwd = gerar(int(p.get("tamanho") or 20), (p.get("tipo") or "senha").lower(),
                    p.get("simbolos", True) not in (False, "false", "nao", "não"))
        try:
            import pyperclip
            pyperclip.copy(pwd)
            return f"Senha de {len(pwd)} caracteres gerada e copiada para a área de transferência."
        except Exception:
            if player:
                player.write_log(f"SYS: Senha gerada: {pwd}")
            return "Senha gerada e mostrada no registro da tela (não consegui copiar)."
    except Exception as e:
        return f"Não consegui gerar a senha: {e}"
