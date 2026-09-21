"""
DECLARAÇÃO DE USO DE INTELIGÊNCIA ARTIFICIAL

Ferramentas: Claude Sonnet 4.6, Gemini 3.1 Pro, Gemini 3.8 Flash, NotebookLM
Etapa: Desenvolvimento
Finalidade: Auxílio na produção de código e debugging
Validação: Código analisado, ajustado e testado por todos os integrantes da equipe

run.py — Ponto de entrada do Estagify Backend
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5001)
