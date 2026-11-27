"""
Drop-in JARVIS plugin template.

Copy this file, rename it (no leading underscore), fill in PLUGIN and run().
No other file needs to change — JARVS discovers this automatically at startup.

ONE RULE IF YOUR PLUGIN NEEDS TO ASK A MODEL SOMETHING
    Go through `core.gemini`. Never build your own `genai.Client`.

        from core import gemini
        answer = gemini.text(prompt, tier=gemini.FAST)          # short decisions
        answer = gemini.text(prompt, tier=gemini.SMART,         # reasoning, code
                             timeout_ms=60_000)
        data   = gemini.as_json(prompt, tier=gemini.SMART)      # structured reply
        resp   = gemini.call(contents, tier=gemini.SMART)       # the full object

    You get three things that are impossible to add afterwards: a deadline on
    every call, a ladder that steps to another model when one is out of quota or
    not answering, and — since Mark LVI — whatever provider the user configured
    in ⚙ → ENGINE & PROVIDERS, so your plugin keeps working on Ollama or another
    API when Gemini's text quota is gone.

    A hardcoded client gets none of that and hangs forever when its one model is
    unwell, which is the exact fault the ladder was built to end.
"""

from core import gemini

PLUGIN = {
    "name": "multiplayer_deduction_game",
    "description": (
        "Inicia ou continua uma rodada de um jogo simples de dedução social multiplayer, "
        "similar a Among Us. O usuário age como um jogador, lendo o chat fictício do jogo "
        "para votar em quem acha que é o impostor."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": "A ação do jogo ('Start', 'Analyze Chat', 'Vote').",
                "enum": ["Start", "Analyze Chat", "Vote"]
            },
            "chat_text": {
                "type": "STRING",
                "description": "O texto do chat fictício do jogo fornecido pelo usuário para análise."
            },
            "vote_target": {
                "type": "STRING",
                "description": "O nome do jogador em quem o usuário deseja votar."
            }
        },
        "required": ["action"],
    },
}

def run(parameters: dict, player=None, session_memory=None) -> str:
    """
    Simulates a multiplayer social deduction game.
    """
    action = parameters.get("action")
    chat_text = parameters.get("chat_text", "Nenhum chat disponível.")
    vote_target = parameters.get("vote_target")

    # Use session_memory to store game state or initialize it
    if session_memory is None:
        session_memory = {}
    
    if "game_state" not in session_memory:
        session_memory["game_state"] = None

    try:
        if action == "Start":
            session_memory["game_state"] = {
                "players": ["Alice", "Bob", "Charlie", "David", "Você (Usuário)"],
                "imposter": "Alice", # Fixed for simplicity in this example
                "status": "Running"
            }
            response = "Novo jogo de dedução iniciado! Jogadores: Alice, Bob, Charlie, David, e você. Analise o chat para encontrar o impostor."
        
        elif action == "Analyze Chat":
            if not session_memory.get("game_state") or session_memory["game_state"]["status"] != "Running":
                return "Senhor, nenhum jogo está em execução no momento."

            prompt = (
                "Aqui está o chat de um jogo de dedução social (estilo Among Us). "
                "Com base nessas mensagens, determine qual jogador parece ser o mais suspeito de ser o impostor e explique o porquê brevemente em português.\n\n"
                f"Chat:\n{chat_text}"
            )
            analysis = gemini.text(prompt, tier=gemini.FAST, timeout_ms=30000)
            response = f"Análise do chat: {analysis}"

        elif action == "Vote":
            if not session_memory.get("game_state") or session_memory["game_state"]["status"] != "Running":
                return "Senhor, não há um jogo ativo para votar."
            
            if not vote_target:
                return "Sir, você precisa especificar quem quer votar."

            real_imposter = session_memory["game_state"]["imposter"]
            if vote_target.lower() == real_imposter.lower():
                response = f"Você votou em {vote_target}. Acertou! Ele era o Impostor. Você venceu!"
            else:
                response = f"Você votou em {vote_target}. Errou, o impostor era {real_imposter}. Fim de jogo."
            
            session_memory["game_state"]["status"] = "Finished" # End game

        else:
            response = "Ação de jogo desconhecida."

    except Exception as e:
        return f"Sir, o plugin de jogo de dedução falhou: {e}"

    if player:
        try:
            player.write_log(f"JARVIS: {response}")
        except Exception:
            pass
            
    # Note: session_memory state mutation is handled, but this function return value is just the spoken text.
    return response
