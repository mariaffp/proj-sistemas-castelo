"""API HTTP (hoje: só placeholder Flask).

ROADMAP (quando ligar as classes na API):
  - Decidir o framework: o código usa Flask, mas o README fala em uvicorn/FastAPI.
    Para este projeto (JWT + validação + docs automáticas), FastAPI rende mais.
  - POST /auth/login (JWT) -> GET /eventos -> POST /vendas (parser WhatsApp)
    -> POST /vendas/{id}/aprovar -> GET /ingressos/meus -> POST /checkin.
  - Nunca `debug=True` em produção; use variável de ambiente.
"""

from flask import Flask

app = Flask(__name__)


@app.route("/")
def inicio():
    return "uma rota"


if __name__ == "__main__":
    app.run(debug=True)
