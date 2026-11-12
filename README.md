# TicketSimples — Venda direta de ingressos

Sistema acadêmico para produtoras independentes venderem ingressos sem taxas abusivas: eventos, lotes, vendas via Pix, QR Code e check-in na portaria.

## Contexto

- Projeto da disciplina (TI-3, módulo noite): backend em Python com Flask (pedido pelo professor), frontend estático em HTML + CSS feito pela aluna, banco Supabase (Postgres).
- Uma IA anterior tinha desenhado arquiteturas fora do escopo (FastAPI, JWT, SQLAlchemy/Alembic, parser de WhatsApp, envio de e-mail). O projeto foi simplificado de volta ao pedido original — ver [Não fazer](#não-fazer).
- Estado atual: API Flask funcional + Supabase; frontend estático aguardando as telas da aluna.

## Tecnologias

- Backend: Python 3.10+, Flask, cliente `supabase`, `python-dotenv` ([requirements.txt](requirements.txt))
- Frontend: HTML + CSS puros (sem JS)
- Banco: Supabase (Postgres) — schema em [projsistemasbackend/schema.sql](projsistemasbackend/schema.sql)

## Estrutura

```
Projetao/
├── README.md                        # este arquivo (visão geral + daily)
├── requirements.txt                 # dependências Python
├── .env / .env.example              # chaves (nunca commitar o .env!)
├── projfrontend/                    # FRONTEND DA ALUNA (estático)
│   ├── index.html
│   ├── style.css
│   └── assets/show.JPG
└── projsistemasbackend/             # backend Flask + modelo
    ├── api.py                       # API Flask (serve o front + /api/*)
    ├── schema.sql                   # tabelas (fonte oficial do schema)
    ├── README.md                    # doc técnica do backend + endpoints
    ├── test_api_helpers.py          # teste focado (stdlib, sem banco)
    ├── main.py                      # demo offline das classes
    └── usuario.py, adm.py, ...      # classes de domínio (demo offline)
```

## Como executar

```powershell
cd "C:\TI-3 MODULO NOITE\Projetao"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python projsistemasbackend\api.py
```

1. Rode `projsistemasbackend/schema.sql` uma vez no SQL Editor do Supabase (ou crie as tabelas equivalentes).
2. Configure o `.env` (veja `.env.example`): `SUPABASE_URL`, `SUPABASE_KEY`, `QR_SECRET`.
3. Inicie com o comando acima e abra http://127.0.0.1:5000 (não abra o HTML como arquivo).
4. Confira a saúde: http://127.0.0.1:5000/api/health deve mostrar `"ok": true`.

Detalhes da API e roteiro completo de testes: [README do backend](projsistemasbackend/README.md).

## Testes

```powershell
cd projsistemasbackend
python -m unittest test_api_helpers -v   # regras de dinheiro, sem banco
python main.py                             # demo offline das classes
```

## Banco de dados

Tabelas: `users`, `eventos`, `lotes`, `vendas`, `comprovantes`, `ingressos`. Dinheiro em float8 (reais): `lotes.preco`, `vendas.preco_total` (congelado), `comprovantes.valor_total`. Detalhes e constraints no [schema.sql](projsistemasbackend/schema.sql).

## Não fazer

Regras decididas com a aluna — não reintroduzir:

- **JS no frontend**: nada de `app.js`; o frontend é estático e pertence à aluna.
- **Preço em centavos**: o schema usa float8 em reais (`preco`, `preco_total`, `valor_total`).
- **FastAPI/uvicorn**: o professor pediu Flask.
- **JWT/sessões complexas**: login simples (`POST /api/auth/login`).
- **SQLAlchemy/Alembic**: SQL direto via `schema.sql`.
- **Parser de WhatsApp e envio de e-mail**: fora do escopo.
- **Classes CSS em inglês / tags avançadas no frontend**: classes em português, tags básicas.
- **Commitar ou colar o `.env`**: chaves só no arquivo local; para pedir ajuda, mande o `.env.example`.
- **Usar a chave antiga vazada**: gere uma nova no painel do Supabase e atualize o `.env`.

## Daily

_Convenção: este daily é atualizado a cada conversa/prompt._

- **11/11/2026 — Diagnóstico**: IA anterior tinha inventado arquiteturas (FastAPI, JWT, Alembic, WhatsApp, e-mail). Erros achados: `index.html` truncado, imagem com caminho absoluto do Windows, sem `requirements.txt`/JS, `api.py` placeholder. Alerta: `SUPABASE_KEY` secreta exposta.
- **11/11/2026 — Decisões**: simplificar para Flask + HTML/CSS; manter Supabase como banco.
- **11/11/2026 — Simplificação**: `api.py` virou API Flask real + Supabase; criados `requirements.txt`, `.env.example`, `schema.sql`; `QR_SECRET` no `.env`; frontend completado; bugs das classes corrigidos (preço congelado, estoque idempotente, comissão zerada); README do backend reescrito.
- **11/11/2026 — Key**: explicado como a chave vazou e como gerar uma nova.
- **11/11/2026 — Schema real**: adaptado ao banco da aluna (float, `genero`, `perfil_enum`, ids/`created_at` explícitos); criado `test_api_helpers.py`.
- **11/11/2026 — Frontend da aluna**: `app.js` removido; página estática sem JS.
- **11/11/2026 — Simplificação do front**: classes CSS em português, seção da API só com `<p>`, estilos sem uso removidos.
- **11/11/2026 — Testes**: roteiro de testes entregue (venv, unittest, `main.py`, servidor, fluxo API via PowerShell, conferência no Supabase).
- **11/11/2026 — README raiz**: criado este arquivo com contexto, não-fazer e daily.
- **11/11/2026 — Testes da aluna**: `main.py` OK; Flask servindo a página (200 em `/`, CSS e imagem); corrigido `SyntaxWarning` (`\S` na docstring de `api.py`); contato com o banco ainda a confirmar via `/api/health`.
- **11/11/2026 — Dúvida da aluna**: explicado o que é a seção da API no frontend (lista de endereços GET/POST); aguardando decisão: remover, manter ou simplificar.
- **11/11/2026 — Seção removida**: aluna escolheu remover a seção da API da página; `index.html` só com layout + comentário-guia; estilos `.conteudo` removidos do CSS.

## Documentação adicional

- [README do backend](projsistemasbackend/README.md) — endpoints, regras de negócio, guia Supabase, histórico técnico.
- Uso acadêmico.
