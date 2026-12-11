"""Configuração PÚBLICA do Firebase.

Apenas valores públicos do app web (api_key e project_id). Nenhuma chave de
criptografia ou credencial de serviço vai para o repositório.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

from core.paths import raiz_recursos

VERSAO_APP = "2.0.0"

MODULOS_DISPONIVEIS = {
    "petshop": "Pet Shop & Clínica",
    "pilates": "Pilates & Estúdio",
    "psicanalise": "Psicanálise & Psicologia",
    "pessoal": "Contador Pessoal & Finanças",
}


class ConfigAusente(RuntimeError):
    pass


@dataclass(frozen=True)
class ConfigFirebase:
    api_key: str
    project_id: str


def carregar_config() -> ConfigFirebase:
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    api_key = os.getenv("FIREBASE_API_KEY", "").strip()
    project_id = os.getenv("FIREBASE_PROJECT_ID", "").strip()

    if not (api_key and project_id):
        arquivo = raiz_recursos() / "config" / "firebase_public.json"
        if arquivo.is_file():
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            api_key = api_key or str(dados.get("api_key", "")).strip()
            project_id = project_id or str(dados.get("project_id", "")).strip()

    if not (api_key and project_id):
        raise ConfigAusente(
            "Configuração do Firebase não encontrada.\n"
            "Crie config/firebase_public.json (veja config/firebase_public.example.json)."
        )
    return ConfigFirebase(api_key=api_key, project_id=project_id)
