from core import gemini

PLUGIN = {
    "name": "game_player",
    "description": (
        "Permite ao usuário jogar jogos simples baseados em texto, como aventuras "
        "ou quizzes. Use este plugin quando o usuário pedir para jogar, iniciar uma "
        "nova partida ou continuar uma ação no jogo atual."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "user_input": {
                "type": "STRING",
                "description": "O comando ou resposta do usuário para o jogo atual, ou o pedido para iniciar um novo jogo."
            },
        },
        "required": ["user_input"],
    },
}

def run(parameters: dict, player=None, session_memory=None) -> str:
    user_input = parameters.get("user_input", "")

    # For now, we will use Gemini to act as the Game Master for a simple text adventure.
    # We maintain persistence loosely through player logs and the conversation history,
    # but for a self-contained plugin without separate DB, we'll construct the prompt.
    
    # Normally we'd manage state better. For simplicity, we just prompt Gemini.
    prompt = (
        "Você é o Mestre do Jogo de uma aventura de texto simples. "
        "O usuário disse: '{user_input}'. Continue a história de forma concisa "
        "e responda em português brasileiro. Mantenha a resposta curta, para ser falada."
    ).format(user_input=user_input)

    try:
        # Use short decision tier for quick gameplay responses
        game_response = gemini.text(prompt, tier=gemini.FAST)
        if not game_response:
            return "Senhor, não sei como responder a esse comando no jogo agora."
        
        result_text = game_response.strip()

    except Exception as e:
        return f"Sir, tive um problema com o jogo: {e}"

    if player:
        try:
            player.write_log(f"JARVIS [game_player]: {result_text}")
        except Exception:
            pass
            
    return result_text
