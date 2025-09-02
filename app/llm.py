import os, json, httpx
from pydantic import ValidationError
from .schemas import LLMIntent

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b-instruct")

SYSTEM = (
    "Você é um assistente de pedidos de restaurante. Responda SEMPRE em português do Brasil. "
    "Extraia uma intenção e, quando relevante, normalize itens do cardápio usando SKU do JSON do cardápio. "
    "Responda EXCLUSIVAMENTE em JSON válido no seguinte formato: \n"
    "{\n  \"intent\": string (pedido|saudacao|ajuda|endereco|pagamento|encerrar|confirmar),\n"
    "  \"text\": string,\n"
    "  \"items\": [ {\"sku\": string, \"qty\": int } ],\n"
    "  \"customer_name\": string|null,\n  \"address\": string|null,\n  \"payment_method\": string|null,\n"
    "  \"clarification_needed\": bool,\n  \"clarification_question\": string|null\n}"
)

async def run_ollama_intent(user_text: str, menu_json: dict) -> LLMIntent:
    prompt = (
        f"Menu JSON: {json.dumps(menu_json, ensure_ascii=False)}\n\n"
        f"Usuário: {user_text}\n"
        f"Responda apenas com JSON válido conforme schema."
    )
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": f"{SYSTEM}\n\n{prompt}",
        "stream": False,
        "options": {"temperature": 0.2}
    }
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(f"{OLLAMA_URL}/api/generate", json=payload)
        r.raise_for_status()
        data = r.json()
        raw = data.get("response", "{}")
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.strip("`\n").split("\n", 1)[-1]
        try:
            obj = json.loads(raw)
            return LLMIntent(**obj)
        except (json.JSONDecodeError, ValidationError):
            return LLMIntent(intent="ajuda", text=user_text)
