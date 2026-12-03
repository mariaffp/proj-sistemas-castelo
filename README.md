# Flima — Venda de ingressos

Sistema acadêmico para produtoras independentes venderem ingressos sem taxas abusivas: eventos, lotes, vendas via Pix, QR Code e check-in na portaria.

## Contexto

- Projeto da disciplina Desenvolvimento Web integrado a Discipla de Projeto de Sistemas. Arquitetura pedida pelos professores: backend em Python com Flask, frontend em HTML + CSS feito por mim, Maria Fernanda, e banco Supabase (Postgres).

## Tecnologias

- Backend: Python, Flask, cliente `supabase`, `python-dotenv` ([requirements.txt](requirements.txt))
- Frontend: HTML + CSS + `script.js` (fetch à API, sem framework). Responsividade no CSS com @media
- Banco: Supabase (Postgres) — schema em [projsistemasbackend/schema.sql](projsistemasbackend/schema.sql)

## Estrutura

```
/
├── README.md                        
├── requirements.txt                
├── .env / .env.example             
├── projfrontend/                    
│   ├── index.html                   
│   ├── evento.html                  
│   ├── compra.html                  
│   ├── conta.html                   
│   ├── style.css
│   ├── script.js
(outros arquivos html)                    
│   └── assets/
└── projsistemasbackend/             
    ├── api.py                       
    ├── schema.sql                   
    ├── README.md                    
    ├── test_api_helpers.py          
    ├── main.py                      
    └── usuario.py, adm.py, ...      
```

## Como executar

(no castelo):
```powershell
cd "C:\TI-3 MODULO NOITE\Projetao"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python projsistemasbackend\api.py
```

Se primeira vez:
1. Rode `projsistemasbackend/schema.sql` uma vez no SQL Editor do Supabase (ou crie as tabelas equivalentes).
2. Configure o `.env` (veja `.env.example`): `SUPABASE_URL`, `SUPABASE_KEY`, `QR_SECRET`.
3. Inicie com o comando acima e abra http://127.0.0.1:5000
4. Confira a saúde: http://127.0.0.1:5000/api/health 

Detalhes da API e roteiro completo de testes: [README do backend](projsistemasbackend/README.md).

## Testes

```powershell
cd projsistemasbackend
python -m unittest test_api_helpers -v   # regras de dinheiro, sem banco
python -m unittest test_perfis -v         # perfis e permissoes, sem banco
python main.py                             
```

## Banco de dados

Tabelas: `users`, `eventos`, `lotes`, `vendas`, `comprovantes`, `ingressos`. Dinheiro em float8 (reais): `lotes.preco`, `vendas.preco_total` (congelado), `comprovantes.valor_total`. Detalhes e constraints no [schema.sql](projsistemasbackend/schema.sql).


## Páginas do site

- `index.html` - início, lista de eventos, sobre e ajuda
- `evento.html` - detalhe do evento com os lotes
- `compra.html` - compra e comprovante do Pix
- `conta.html` - login, cadastro, perfil e meus ingressos
- `meus-eventos.html` - eventos do vendedor + vendas pra aprovar
- `criar-evento.html` - cadastrar evento novo
- `editar-evento.html` - editar evento e lotes
- `admin.html` - gerenciar vendedores e portaria
- `duvidas.html` - dúvidas que chegaram pelo site
- `portaria.html` - validar ingresso na entrada

## Perfis

- ADMIN - sou eu, cuido dos vendedores (criar, bloquear, comissão, senha)
- VENDEDOR - cria os eventos dele e aprova as vendas
- VALIDADOR - portaria, só faz check-in
- COMPRADOR - não tem login, compra direto pelo site

## Documentação adicional

- [README do backend](projsistemasbackend/README.md) — endpoints, regras de negócio, guia Supabase, histórico técnico.
- Uso acadêmico.
