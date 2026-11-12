r"""API Flask do sistema de ingressos (backend simples + Supabase).

Como rodar (da raiz do projeto):
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python projsistemasbackend\api.py
    abra http://127.0.0.1:5000

O Flask serve o frontend (pasta projfrontend/) e os endpoints /api/*.
As classes de domínio (usuario.py, evento.py, ...) continuam valendo para a
demo offline: `python main.py` dentro de projsistemasbackend/.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import sys
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    sys.exit("Falta o pacote python-dotenv. Rode: pip install -r requirements.txt")

try:
    from supabase import create_client
except ImportError:
    sys.exit("Falta o pacote supabase. Rode: pip install -r requirements.txt")

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash

# ---------------------------------------------------------------- config

BASE_DIR = Path(__file__).resolve().parent          # projsistemasbackend/
FRONT_DIR = BASE_DIR.parent / "projfrontend"        # projfrontend/

load_dotenv(BASE_DIR / ".env")          # permite .env ao lado do api.py
load_dotenv(BASE_DIR.parent / ".env")   # ou .env na raiz do projeto

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip()
QR_SECRET = os.getenv("QR_SECRET", "").strip()

if not SUPABASE_URL or not SUPABASE_KEY:
    sys.exit("Configure SUPABASE_URL e SUPABASE_KEY no .env (veja o .env.example).")
if not QR_SECRET:
    sys.exit("Configure QR_SECRET no .env (veja o .env.example).")

sb = create_client(SUPABASE_URL, SUPABASE_KEY)

app = Flask(__name__, static_folder=str(FRONT_DIR), static_url_path="")

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")

# ------------------------------------------------------------ helpers


def erro(msg, status=400):
    return jsonify({"erro": msg}), status


def agora_iso():
    return datetime.now(timezone.utc).isoformat()


def validar_dinheiro(valor) -> float:
    """Reais como float com 2 casas (o schema usa float8, não centavos)."""
    try:
        arredondado = round(float(valor), 2)
    except (TypeError, ValueError):
        raise ValueError("valor monetário inválido")
    if arredondado <= 0:
        raise ValueError("valor precisa ser maior que zero")
    return arredondado


def valores_iguais(a, b, tolerancia=0.005) -> bool:
    """Compara floats de dinheiro com tolerância (== exato falha em float)."""
    return abs(float(a) - float(b)) <= tolerancia


def exigir(body, *nomes):
    faltando = [n for n in nomes if body.get(n) in (None, "")]
    if faltando:
        raise ValueError("campos obrigatórios faltando: " + ", ".join(faltando))


def email_valido(email) -> bool:
    return bool(EMAIL_RE.match(email or ""))


def idade_em(data_nasc, data_ref=None) -> int:
    nasc = date.fromisoformat(data_nasc)   # espera "AAAA-MM-DD"
    ref = data_ref or date.today()
    return ref.year - nasc.year - ((ref.month, ref.day) < (nasc.month, nasc.day))


def gerar_qr(venda_id, numero, total) -> str:
    """QR = HMAC(payload, QR_SECRET): verificável e único por ingresso."""
    payload = f"venda={venda_id}|ing={numero}/{total}"
    return hmac.new(QR_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()


UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def primeira(tabela, coluna, valor):
    """Primeira linha onde coluna == valor, ou None."""
    if coluna == "id" or coluna.endswith("_id"):
        if not UUID_RE.match(str(valor or "")):  # id malformado = não achou
            return None
    res = sb.table(tabela).select("*").eq(coluna, valor).limit(1).execute()
    return res.data[0] if res.data else None


def buscar_comprador_ou_criar(nome, cpf, email, data_nascimento):
    """Compra sem cadastro prévio: acha o comprador por CPF/e-mail ou cria."""
    if not email_valido(email):
        raise ValueError("e-mail inválido")
    try:
        idade_em(data_nascimento)
    except (TypeError, ValueError):
        raise ValueError("data_nascimento inválida (use AAAA-MM-DD)")
    user = primeira("users", "cpf", cpf.strip())
    if user is None:
        user = primeira("users", "email", email.strip().lower())
    if user is None:
        res = sb.table("users").insert({
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "nome": nome.strip(),
            "email": email.strip().lower(),
            "cpf": cpf.strip(),
            # comprador criado na compra; senha aleatória até ele definir uma
            "senha_hash": generate_password_hash(os.urandom(16).hex()),
            "role": "COMPRADOR",
            "perfil_enum": "COMPRADOR",
            "ativo": True,
            "data_nascimento": data_nascimento,
        }).execute()
        if not res.data:
            raise ValueError("não foi possível cadastrar o comprador")
        user = res.data[0]
    return user


# ------------------------------------------------------------ frontend

@app.route("/")
def inicio():
    return send_from_directory(app.static_folder, "index.html")


# ------------------------------------------------------------ sistema

@app.route("/api/health")
def health():
    try:
        sb.table("eventos").select("id").limit(1).execute()
        return jsonify({"ok": True, "supabase": True})
    except Exception as exc:  # mostra o motivo p/ facilitar o debug
        return jsonify({"ok": False, "supabase": False,
                        "detalhe": str(exc)[:300]}), 500


# ------------------------------------------------------------ eventos

@app.route("/api/eventos")
def listar_eventos():
    try:
        eventos = sb.table("eventos").select("*").execute().data or []
        lotes = sb.table("lotes").select("*").execute().data or []
    except Exception as exc:
        return erro(f"falha ao consultar o banco: {exc}"[:300], 500)
    por_evento: dict = {}
    for lote in lotes:
        por_evento.setdefault(lote["evento_id"], []).append(lote)
    for evento in eventos:
        evento["lotes"] = por_evento.get(evento["id"], [])
    return jsonify(eventos)


@app.route("/api/eventos", methods=["POST"])
def criar_evento():
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "titulo", "data_evento")
        try:
            datetime.fromisoformat(str(body["data_evento"]).replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("data_evento inválida (use ISO, ex: 2026-12-15T20:00)")
        lotes_body = body.get("lotes") or []
        if not isinstance(lotes_body, list):
            raise ValueError("lotes precisa ser uma lista")
        lotes_ok = []
        for lote in lotes_body:  # valida TUDO antes de criar o evento
            if not isinstance(lote, dict):
                continue  # ignora lote incompleto em vez de falhar tudo
            nome = str(lote.get("nome") or "").strip()
            try:
                qtd = int(lote.get("quantidade", 0))
            except (TypeError, ValueError):
                continue
            if not nome or qtd <= 0:
                continue
            lotes_ok.append({"nome": nome, "quantidade": qtd,
                             "preco": validar_dinheiro(lote.get("preco")),
                             "genero": str(lote.get("genero") or "").strip() or None})
        cap = body.get("capacidade_total")
        evento = {
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "titulo": str(body["titulo"]).strip(),
            "descricao": str(body.get("descricao") or "").strip() or None,
            "data_evento": body["data_evento"],
            "local": str(body.get("local") or "").strip() or None,
            "idade_minima": max(0, int(body.get("idade_minima", 0))),
            "capacidade_total": int(cap) if cap not in (None, "") else None,
        }
        if body.get("produtor_id"):
            evento["produtor_id"] = body["produtor_id"]
        res = sb.table("eventos").insert(evento).execute()
        if not res.data:
            return erro("não foi possível criar o evento", 500)
        novo = res.data[0]
        lotes_criados = []
        for lote in lotes_ok:
            payload = {
                "id": str(uuid.uuid4()),
                "created_at": agora_iso(),
                "evento_id": novo["id"],
                "nome": lote["nome"],
                "preco": lote["preco"],
                "quantidade_total": lote["quantidade"],
                "quantidade_disponivel": lote["quantidade"],
                "ativo": True,
            }
            if lote["genero"]:
                payload["genero"] = lote["genero"]
            r = sb.table("lotes").insert(payload).execute()
            if r.data:
                lotes_criados.append(r.data[0])
        novo["lotes"] = lotes_criados
        return jsonify(novo), 201
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha ao criar evento: {exc}"[:300], 500)


# ------------------------------------------------------------ vendas

@app.route("/api/vendas", methods=["POST"])
def criar_venda():
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "lote_id", "quantidade", "nome", "cpf",
              "email", "data_nascimento")
        qtd = int(body["quantidade"])
        if qtd <= 0:
            raise ValueError("quantidade precisa ser maior que zero")
        lote = primeira("lotes", "id", body["lote_id"])
        if lote is None:
            return erro("lote não encontrado", 404)
        if not lote["ativo"]:
            return erro("lote inativo", 409)
        evento = primeira("eventos", "id", lote["evento_id"])
        if evento is None:
            return erro("evento do lote não encontrado", 404)
        comprador = buscar_comprador_ou_criar(
            body["nome"], body["cpf"], body["email"], body["data_nascimento"])
        if not comprador.get("ativo", True):
            return erro("comprador bloqueado", 403)
        if comprador.get("data_nascimento") is None:
            return erro("comprador sem data de nascimento cadastrada", 400)
        if idade_em(comprador["data_nascimento"]) < (evento.get("idade_minima") or 0):
            return erro("idade abaixo da classificação do evento", 403)
        vendedor_id = None
        codigo = (body.get("codigo_vendedor") or "").strip()
        if codigo:
            vend = primeira("users", "codigo_vendedor", codigo)
            if vend is None or vend.get("role") != "VENDEDOR":
                return erro("código de vendedor inválido", 404)
            vendedor_id = vend["id"]
        # baixa de estoque otimista: só confirma se ninguém vendeu no meio
        atual = lote["quantidade_disponivel"]
        if qtd > atual:
            return erro("estoque insuficiente", 409)
        baixa = sb.table("lotes").update(
            {"quantidade_disponivel": atual - qtd}
        ).eq("id", lote["id"]).eq("quantidade_disponivel", atual).execute()
        if not baixa.data:
            return erro("estoque mudou durante a compra, tente de novo", 409)
        try:
            preco_lote = float(lote["preco"])
        except (TypeError, ValueError):
            return erro("lote com preço inválido no banco", 500)
        # total CONGELADO: mudança futura no preço do lote não afeta a venda
        preco_total = round(qtd * preco_lote, 2)
        res = sb.table("vendas").insert({
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "evento_id": evento["id"],
            "lote_id": lote["id"],
            "vendedor_id": vendedor_id,
            "comprador_id": comprador["id"],
            "quantidade": qtd,
            "preco_total": preco_total,
            "status": "PENDENTE",
        }).execute()
        if not res.data:
            return erro("não foi possível registrar a venda", 500)
        venda = res.data[0]
        return jsonify(venda), 201
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha ao criar venda: {exc}"[:300], 500)


@app.route("/api/vendas/<venda_id>/comprovante", methods=["POST"])
def anexar_comprovante(venda_id):
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "id_pix", "valor")
        venda = primeira("vendas", "id", venda_id)
        if venda is None:
            return erro("venda não encontrada", 404)
        if venda["status"] != "PENDENTE":
            return erro("só vendas PENDENTES recebem comprovante", 409)
        try:
            total = round(float(venda["preco_total"]), 2)
        except (TypeError, ValueError):
            return erro("venda com total inválido no banco", 500)
        if not valores_iguais(validar_dinheiro(body["valor"]), total):
            return erro("valor do comprovante difere do total da venda", 400)
        id_pix = str(body["id_pix"]).strip()
        if primeira("comprovantes", "id_pix", id_pix) is not None:
            return erro("este Pix já foi usado em outra venda", 409)
        res = sb.table("comprovantes").insert({
            "id": str(uuid.uuid4()),
            "created_at": agora_iso(),
            "venda_id": venda["id"],
            "id_pix": id_pix,
            "valor_total": total,
            "data_pagamento": agora_iso(),
            "status": "VALIDO",
        }).execute()
        if not res.data:
            return erro("não foi possível anexar o comprovante", 500)
        return jsonify(res.data[0]), 201
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        msg = str(exc).lower()
        if "duplicate" in msg or "unique" in msg:
            return erro("este Pix já foi usado em outra venda", 409)
        return erro(f"falha ao anexar comprovante: {exc}"[:300], 500)


@app.route("/api/vendas/<venda_id>/aprovar", methods=["POST"])
def aprovar_venda(venda_id):
    try:
        venda = primeira("vendas", "id", venda_id)
        if venda is None:
            return erro("venda não encontrada", 404)
        if venda["status"] != "PENDENTE":
            return erro("só vendas PENDENTES podem ser aprovadas", 409)
        if primeira("comprovantes", "venda_id", venda["id"]) is None:
            return erro("venda sem comprovante anexado", 409)
        if primeira("ingressos", "venda_id", venda["id"]) is not None:
            return erro("ingressos desta venda já foram emitidos", 409)
        comprador = primeira("users", "id", venda["comprador_id"])
        if comprador is None:
            return erro("comprador da venda não encontrado", 404)
        ingressos = []
        for i in range(venda["quantidade"]):
            r = sb.table("ingressos").insert({
                "id": str(uuid.uuid4()),
                "created_at": agora_iso(),
                "venda_id": venda["id"],
                "lote_id": venda["lote_id"],
                "nome_titular": comprador["nome"],
                "cpf_titular": comprador["cpf"],
                "email_titular": comprador["email"],
                "qr_hash": gerar_qr(venda["id"], i + 1, venda["quantidade"]),
                "status_acesso": "DISPONIVEL",
            }).execute()
            if not r.data:
                return erro("falha ao emitir ingressos", 500)
            ingressos.append(r.data[0])
        sb.table("vendas").update({"status": "APROVADA"}).eq("id", venda["id"]).execute()
        venda["status"] = "APROVADA"
        return jsonify({"venda": venda, "ingressos": ingressos})
    except Exception as exc:
        return erro(f"falha ao aprovar venda: {exc}"[:300], 500)


@app.route("/api/vendas/<venda_id>/cancelar", methods=["POST"])
def cancelar_venda(venda_id):
    try:
        venda = primeira("vendas", "id", venda_id)
        if venda is None:
            return erro("venda não encontrada", 404)
        if venda["status"] in ("CANCELADA", "REPROVADA"):
            return erro("venda já finalizada", 409)
        lote = primeira("lotes", "id", venda["lote_id"])
        # trava otimista: se outra requisição finalizou no meio, nada muda
        upd = sb.table("vendas").update({"status": "CANCELADA"}
            ).eq("id", venda["id"]).eq("status", venda["status"]).execute()
        if not upd.data:
            return erro("venda já finalizada", 409)
        if lote is not None:  # devolve o estoque uma única vez
            sb.table("lotes").update(
                {"quantidade_disponivel":
                 lote["quantidade_disponivel"] + venda["quantidade"]}
            ).eq("id", lote["id"]).execute()
        sb.table("ingressos").update(
            {"status_acesso": "CANCELADO"}).eq("venda_id", venda["id"]).execute()
        venda["status"] = "CANCELADA"
        return jsonify(venda)
    except Exception as exc:
        return erro(f"falha ao cancelar venda: {exc}"[:300], 500)


# ------------------------------------------------------------ ingressos

@app.route("/api/ingressos")
def meus_ingressos():
    email = (request.args.get("email") or "").strip().lower()
    if not email_valido(email):
        return erro("informe um e-mail válido (?email=...)")
    try:
        res = sb.table("ingressos").select("*").eq("email_titular", email).execute()
        return jsonify(res.data or [])
    except Exception as exc:
        return erro(f"falha ao consultar ingressos: {exc}"[:300], 500)


@app.route("/api/checkin", methods=["POST"])
def checkin():
    body = request.get_json(silent=True) or {}
    qr = (body.get("qr_hash") or "").strip()
    if not qr:
        return erro("informe o qr_hash")
    try:
        ing = primeira("ingressos", "qr_hash", qr)
        if ing is None:
            return erro("ingresso não encontrado", 404)
        if ing["status_acesso"] != "DISPONIVEL":
            return erro("ingresso já utilizado ou cancelado", 409)
        # trava anti duplo check-in: só atualiza se ainda DISPONIVEL
        ok = sb.table("ingressos").update(
            {"status_acesso": "UTILIZADO", "data_checkin": agora_iso()}
        ).eq("id", ing["id"]).eq("status_acesso", "DISPONIVEL").execute()
        if not ok.data:
            return erro("ingresso já utilizado ou cancelado", 409)
        return jsonify(ok.data[0])
    except Exception as exc:
        return erro(f"falha no check-in: {exc}"[:300], 500)


# ------------------------------------------------------------ login

@app.route("/api/auth/login", methods=["POST"])
def login():
    """Login simples (sem JWT): confere e-mail + senha e devolve o perfil."""
    body = request.get_json(silent=True) or {}
    try:
        exigir(body, "email", "senha")
        user = primeira("users", "email", body["email"].strip().lower())
        if user is None or not user.get("ativo", True):
            return erro("e-mail ou senha inválidos", 401)
        if not check_password_hash(user["senha_hash"], body["senha"]):
            return erro("e-mail ou senha inválidos", 401)
        return jsonify({"id": user["id"], "nome": user["nome"],
                        "email": user["email"], "role": user["role"]})
    except ValueError as exc:
        return erro(str(exc))
    except Exception as exc:
        return erro(f"falha no login: {exc}"[:300], 500)


if __name__ == "__main__":
    # debug=True é para rodar local na apresentação; em produção use FLASK_DEBUG=0
    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    app.run(host="127.0.0.1", port=5000, debug=debug)
