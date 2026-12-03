// Pela minha negação, falta de habilidade e paciência, no JAVASCRIPT eu não consegui fazer nada sem IA, sendo transparente.

function guardarSessao(token, perfil) {
    sessionStorage.setItem("flima_token", token);
    sessionStorage.setItem("flima_perfil", JSON.stringify(perfil));
}

function pegarToken() {
    return sessionStorage.getItem("flima_token") || "";
}

function pegarPerfil() {
    try {
        return JSON.parse(sessionStorage.getItem("flima_perfil") || "null");
    } catch (e) {
        return null;
    }
}

function sair() {
    sessionStorage.removeItem("flima_token");
    sessionStorage.removeItem("flima_perfil");
}


function esc(texto) {
    return String(texto === null || texto === undefined ? "" : texto)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function moeda(valor) {
    return Number(valor).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function formatarDia(iso) {
    if (!iso) return "-";
    const data = new Date(iso);
    if (isNaN(data)) return String(iso);
    return data.toLocaleDateString("pt-BR");
}

function formatarDataHora(iso) {
    if (!iso) return "-";
    const data = new Date(iso);
    if (isNaN(data)) return String(iso);
    return data.toLocaleString("pt-BR", {
        day: "2-digit", month: "2-digit", year: "numeric",
        hour: "2-digit", minute: "2-digit"
    });
}

function lerParam(nome) {
    return new URLSearchParams(window.location.search).get(nome) || "";
}

var RETORNO_TEMPO = {};

function dizer(id, mensagem, ok) {
    const el = document.getElementById(id);
    if (!el) return;
    if (RETORNO_TEMPO[id]) {
        clearTimeout(RETORNO_TEMPO[id]);
        RETORNO_TEMPO[id] = null;
    }
    el.textContent = mensagem || "";
    el.classList.remove("retorno-ok", "retorno-erro");
    if (!mensagem) {
        el.style.display = "none";
        return;
    }
    el.style.display = "block";
    el.classList.add(ok ? "retorno-ok" : "retorno-erro");
    if (!el.getAttribute("role")) el.setAttribute("role", "status");
    if (ok) {
        RETORNO_TEMPO[id] = setTimeout(function () {
            el.style.display = "none";
            RETORNO_TEMPO[id] = null;
        }, 6000);
    }
}

async function chamarApi(caminho, opcoes) {
    const cfg = opcoes || {};
    const cabecalhos = { "Content-Type": "application/json" };
    const comToken = cfg.comToken || false;
    if (comToken) {
        const token = pegarToken();
        if (!token) throw new Error("Entre com seu login primeiro.");
        cabecalhos["Authorization"] = "Bearer " + token;
    }
    let resposta;
    try {
        resposta = await fetch(caminho, {
            method: cfg.metodo || "GET",
            headers: cabecalhos,
            body: cfg.corpo ? JSON.stringify(cfg.corpo) : undefined
        });
    } catch (e) {
        throw new Error("Não consegui falar com o servidor. Rode a API e abra via http://127.0.0.1:5000 (não abra o HTML como arquivo).");
    }
    let dados = null;
    try {
        dados = await resposta.json();
    } catch (e) {
        dados = null;
    }
    if (!resposta.ok) {
        if (resposta.status === 401 && comToken) sair();
        const msg = (dados && dados.erro) || ("Falha " + resposta.status);
        throw new Error(msg);
    }
    return dados;
}

async function listarEventos() {
    return await chamarApi("/api/eventos");
}

async function mapaLotes() {
    const eventos = await listarEventos();
    const mapa = {};
    eventos.forEach(function (ev) {
        (ev.lotes || []).forEach(function (lote) {
            mapa[lote.id] = { evento: ev, lote: lote };
        });
    });
    return { eventos: eventos, mapa: mapa };
}


// Foto real do banco (foto_url); sem foto, placeholder neutro (nunca de outro evento).
var FOTO_PLACEHOLDER = "data:image/svg+xml," + encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="240">' +
    '<rect width="400" height="240" fill="#eed1f1"/>' +
    '<rect x="90" y="70" width="220" height="100" rx="10" fill="none" ' +
    'stroke="#8b0020" stroke-width="4" stroke-dasharray="10 6"/>' +
    '<text x="200" y="130" text-anchor="middle" font-family="Arial" ' +
    'font-size="24" fill="#8b0020">Sem foto</text></svg>');

function fotoEvento(ev) {
    const foto = ((ev && ev.foto_url) || "").trim();
    if (!foto) return FOTO_PLACEHOLDER;
    if (foto.indexOf("://") >= 0 || foto.indexOf("data:") === 0 ||
        foto.charAt(0) === "/" || foto.indexOf("assets/") === 0) return foto;
    return "assets/" + foto;
}

function cartaoHtml(ev) {
    const img = fotoEvento(ev);
    const link = "evento.html?id=" + encodeURIComponent(ev.id);
    return '<div class="cartao"><div class="cartao-giro">' +
        '<div class="cartao-frente">' +
        '<img src="' + esc(img) + '" alt="' + esc(ev.titulo) +
        '" onerror="this.onerror=null;this.src=FOTO_PLACEHOLDER;">' +
        "<h3>" + esc(ev.titulo) + "</h3>" +
        "<p>" + esc(formatarDia(ev.data_evento)) + "</p>" +
        '<a href="' + link + '" class="botao">Ver detalhes</a>' +
        "</div>" +
        '<div class="cartao-tras">' +
        "<p>" + esc(ev.local || "-") + ". Idade minima: " +
        esc(ev.idade_minima || 0) + " anos.</p>" +
        '<a href="' + link + '" class="botao">Abrir evento</a>' +
        "</div></div></div>";
}

var IMAGENS_BANNER = [
    { foto: "assets/show.JPG", texto: "Banner Eventos" },
    { foto: "assets/show2.JPG", texto: "Show ao vivo" },
    { foto: "assets/teatro.JPG", texto: "Peca de teatro" }
];
var INDICE_BANNER = 0;

function girarBanner(passo) {
    INDICE_BANNER = (INDICE_BANNER + passo + IMAGENS_BANNER.length) % IMAGENS_BANNER.length;
    const img = document.getElementById("img-banner");
    if (img) {
        img.src = IMAGENS_BANNER[INDICE_BANNER].foto;
        img.alt = IMAGENS_BANNER[INDICE_BANNER].texto;
    }
}

async function initIndex() {
    const formAjuda = document.getElementById("form-ajuda");
    if (formAjuda) {
        formAjuda.addEventListener("submit", async function (e) {
            e.preventDefault();
            try {
                await chamarApi("/api/duvidas", {
                    metodo: "POST",
                    corpo: {
                        pergunta: document.getElementById("pergunta").value.trim(),
                        email: document.getElementById("email").value.trim()
                    }
                });
                dizer("retorno-ajuda", "Dúvida enviada! Retornaremos pelo e-mail.", true);
                e.target.reset();
            } catch (err) {
                dizer("retorno-ajuda", err.message, false);
            }
        });
    }
    const setaEsq = document.querySelector(".seta.esquerda");
    const setaDir = document.querySelector(".seta.direita");
    if (setaEsq) setaEsq.addEventListener("click", function () { girarBanner(-1); });
    if (setaDir) setaDir.addEventListener("click", function () { girarBanner(1); });
    try {
        const eventos = await listarEventos();
        if (!eventos.length) {
            document.getElementById("lista-eventos").innerHTML = "";
            dizer("retorno-eventos", "Nenhum evento publicado ainda.", false);
            return;
        }
        document.getElementById("lista-eventos").innerHTML =
            eventos.map(cartaoHtml).join("");
    } catch (e) {
        document.getElementById("lista-eventos").innerHTML = "";
        dizer("retorno-eventos", "Nao deu para carregar os eventos: " + e.message, false);
    }
}


async function initEvento() {
    try {
        const eventos = await listarEventos();
        const id = lerParam("id");
        let escolhido = null;
        eventos.forEach(function (ev) {
            if (ev.id === id) escolhido = ev;
        });
        if (!escolhido && !id && eventos.length) escolhido = eventos[0];
        if (!escolhido) {
            document.getElementById("titulo-evento").textContent = "Evento nao encontrado";
            document.getElementById("corpo-lotes").innerHTML =
                '<tr><td colspan="4">Nenhum lote para mostrar.</td></tr>';
            dizer("retorno-evento", "Volte e escolha um evento na pagina inicial.", false);
            return;
        }
        document.getElementById("titulo-evento").textContent = escolhido.titulo;
        const foto = document.querySelector(".foto-evento");
        if (foto) {
            foto.onerror = function () { foto.onerror = null; foto.src = FOTO_PLACEHOLDER; };
            foto.src = fotoEvento(escolhido);
            foto.alt = escolhido.titulo;
        }
        document.getElementById("data-evento").textContent = formatarDataHora(escolhido.data_evento);
        document.getElementById("local-evento").textContent = escolhido.local || "-";
        document.getElementById("descricao-evento").textContent = escolhido.descricao || "-";
        document.getElementById("idade-evento").textContent = (escolhido.idade_minima || 0) + " anos";
        const corpo = document.getElementById("corpo-lotes");
        const lotes = escolhido.lotes || [];
        if (!lotes.length) {
            corpo.innerHTML = '<tr><td colspan="4">Sem lotes publicados.</td></tr>';
            return;
        }
        corpo.innerHTML = lotes.map(function (lote) {
            const disp = lote.quantidade_disponivel || 0;
            const pode = lote.ativo && disp > 0;
            const acao = pode
                ? '<a href="compra.html?evento=' + encodeURIComponent(escolhido.id) +
                  "&lote=" + encodeURIComponent(lote.id) + '" class="botao">Comprar</a>'
                : "Esgotado";
            return "<tr><td>" + esc(lote.nome) + "</td><td>" + esc(moeda(lote.preco)) +
                "</td><td>" + esc(disp) + "</td><td>" + acao + "</td></tr>";
        }).join("");
    } catch (e) {
        dizer("retorno-evento", "Nao deu para carregar o evento: " + e.message, false);
    }
}


async function initCompra() {
    try {
        if (pegarToken() && pegarPerfil()) {
            const eu = await chamarApi("/api/auth/eu", { comToken: true });
            if (eu.nome) document.getElementById("campo-nome").value = eu.nome;
            if (eu.cpf) document.getElementById("campo-cpf").value = eu.cpf;
            if (eu.email) document.getElementById("campo-email").value = eu.email;
            if (eu.data_nascimento) document.getElementById("campo-nascimento").value = eu.data_nascimento;
        }
    } catch (e2) {
        // segue sem preencher (a compra anonima continua valendo)
    }
    const idEvento = lerParam("evento");
    const idLote = lerParam("lote");
    try {
        const dados = await mapaLotes();
        const eventos = dados.eventos;
        let escolhido = null;
        eventos.forEach(function (ev) {
            if (ev.id === idEvento) escolhido = ev;
        });
        if (!escolhido && idLote && dados.mapa[idLote]) escolhido = dados.mapa[idLote].evento;
        if (!escolhido) {
            dizer("retorno-compra", "Escolha um evento.", false);
            return;
        }
        document.getElementById("resumo-compra").textContent =
            "Evento: " + escolhido.titulo + " — " + formatarDia(escolhido.data_evento);
        const sel = document.getElementById("selecao-lote");
        sel.innerHTML = (escolhido.lotes || []).map(function (lote) {
            const disp = lote.quantidade_disponivel || 0;
            const rotulo = lote.nome + " — " + moeda(lote.preco) + " (" + disp + " disp.)";
            const travado = (!lote.ativo || disp <= 0) ? " disabled" : "";
            const marcado = (lote.id === idLote) ? " selected" : "";
            return '<option value="' + esc(lote.id) + '"' + travado + marcado + ">" +
                esc(rotulo) + "</option>";
        }).join("");
    } catch (e) {
        dizer("retorno-compra", "Não deu para carregar o evento: " + e.message, false);
    }
    document.getElementById("form-compra").addEventListener("submit", async function (e) {
        e.preventDefault();
        const corpo = {
            lote_id: document.getElementById("selecao-lote").value,
            quantidade: Number(document.getElementById("campo-quantidade").value),
            nome: document.getElementById("campo-nome").value.trim(),
            cpf: document.getElementById("campo-cpf").value.trim(),
            email: document.getElementById("campo-email").value.trim(),
            data_nascimento: document.getElementById("campo-nascimento").value,
            codigo_vendedor: document.getElementById("campo-codigo").value.trim()
        };
        try {
            const venda = await chamarApi("/api/vendas", { metodo: "POST", corpo: corpo });
            document.getElementById("passo-comprovante").style.display = "block";
            document.getElementById("resumo-venda").textContent =
                "Venda " + venda.id + " criada (PENDENTE). Total: " + moeda(venda.preco_total) + ".";
            document.getElementById("campo-valor").value = Number(venda.preco_total).toFixed(2);
            document.getElementById("form-compra").style.display = "none";
            document.getElementById("form-comprovante").setAttribute("data-venda", venda.id);
            dizer("retorno-compra", "Venda criada! Agora anexe o comprovante Pix.", true);
        } catch (err) {
            dizer("retorno-compra", err.message, false);
        }
    });
    document.getElementById("form-comprovante").addEventListener("submit", async function (e) {
        e.preventDefault();
        const vendaId = e.target.getAttribute("data-venda") || "";
        try {
            await chamarApi("/api/vendas/" + encodeURIComponent(vendaId) + "/comprovante", {
                metodo: "POST",
                corpo: {
                    id_pix: document.getElementById("campo-pix").value.trim(),
                    valor: Number(document.getElementById("campo-valor").value)
                }
            });
            dizer("retorno-compra", "Comprovante anexado! Aguarde a aprovação.", true);
            document.getElementById("form-comprovante").style.display = "none";
        } catch (err) {
            dizer("retorno-compra", err.message, false);
        }
    });
}


function mostrarAreasLogadas() {
    const perfil = pegarPerfil();
    const logado = !!pegarToken() && !!perfil;
    document.getElementById("form-login").style.display = logado ? "none" : "block";
    document.getElementById("area-logada").style.display = logado ? "block" : "none";
    document.getElementById("secao-senha").style.display = logado ? "block" : "none";
    document.getElementById("secao-cadastro").style.display = logado ? "none" : "block";
    document.getElementById("conta-info").textContent = logado
        ? ("Nome: " + perfil.nome + " — E-mail: " + perfil.email + " — Perfil: " + perfil.role)
        : "Entre para ver seus dados.";
    const botoes = document.getElementById("botoes-perfil");
    if (!logado) {
        botoes.innerHTML = "";
        document.getElementById("busca-email").value = "";
        return;
    }
    document.getElementById("ola-usuario").textContent =
        "Ola, " + perfil.nome + " (" + perfil.role + ")";
    let html = "";
    if (perfil.role === "ADMIN") html += '<p><a href="admin.html" class="botao">Abrir administracao</a></p><p><a href="duvidas.html" class="botao">Duvidas recebidas</a></p>';
    if (perfil.role === "VENDEDOR") html += '<p><a href="meus-eventos.html" class="botao">Meus eventos</a></p>';
    if (perfil.role === "VALIDADOR") html += '<p><a href="portaria.html" class="botao">Abrir portaria</a></p>';
    botoes.innerHTML = html;
    const busca = document.getElementById("busca-email");
    if (busca && !busca.value) busca.value = perfil.email;
}

async function carregarVendas() {
    try {
        const vendas = await chamarApi("/api/vendas?status=PENDENTE", { comToken: true });
        const corpo = document.getElementById("corpo-vendas");
        if (!vendas.length) {
            corpo.innerHTML = '<tr><td colspan="6">Nenhuma venda pendente.</td></tr>';
            return;
        }
        corpo.innerHTML = vendas.map(function (v) {
            const comp = v.comprovante ? ("Sim (" + v.comprovante.id_pix + ")") : "Nao";
            return "<tr><td>" + esc(v.evento_titulo || "-") + "</td>" +
                "<td>" + esc(v.lote_nome || "-") + "</td>" +
                "<td>" + esc(v.quantidade) + "</td>" +
                "<td>" + esc(moeda(v.preco_total)) + "</td>" +
                "<td>" + esc(v.comprador_nome || "-") + "<br>" + esc(comp) + "</td>" +
                '<td><button type="button" class="botao" data-acao="aprovar" data-id="' +
                esc(v.id) + '">Aprovar</button> ' +
                '<button type="button" class="botao" data-acao="cancelar" data-id="' +
                esc(v.id) + '">Cancelar</button></td></tr>';
        }).join("");
    } catch (err) {
        dizer("retorno-vendedor", err.message, false);
    }
}

var MEUS_EVENTOS = [];

function linhaLoteHtml() {
    return '<div class="linha-lote">' +
        '<label class="campo">Lote: <input type="text" name="lote-nome" placeholder="Nome"></label>' +
        '<label class="campo">Qtd: <input type="number" name="lote-qtd" min="1" placeholder="Qtd"></label>' +
        '<label class="campo">Preco: <input type="text" name="lote-preco" placeholder="80.00"></label>' +
        '<label class="campo">Genero: <input type="text" name="lote-genero" placeholder="Pista"></label>' +
        "</div>";
}

function paraDataLocal(iso) {
    const d = new Date(iso);
    if (isNaN(d)) return "";
    function dois(n) { return (n < 10 ? "0" : "") + n; }
    return d.getFullYear() + "-" + dois(d.getMonth() + 1) + "-" + dois(d.getDate()) +
        "T" + dois(d.getHours()) + ":" + dois(d.getMinutes());
}

function limparFormEvento() {
    document.getElementById("form-evento").reset();
    document.getElementById("evento-idade").value = "0";
    document.getElementById("lista-lotes-form").innerHTML = linhaLoteHtml();
}

function normalizarPreco(texto) {
    const bruto = String(texto === null || texto === undefined ? "" : texto).trim().replace(",", ".");
    if (!bruto) return null;
    const valor = Number(bruto);
    if (!isFinite(valor) || valor <= 0) return null;
    return bruto;
}

function lerLotesForm() {
    const linhas = document.querySelectorAll("#lista-lotes-form .linha-lote");
    const lotes = [];
    linhas.forEach(function (linha) {
        const nome = linha.querySelector('[name="lote-nome"]').value.trim();
        const qtd = parseInt(linha.querySelector('[name="lote-qtd"]').value, 10);
        if (!nome || !(qtd > 0)) return;
        const preco = normalizarPreco(linha.querySelector('[name="lote-preco"]').value);
        if (preco === null) {
            throw new Error('Informe um valor maior que zero. Exemplo: 80,00');
        }
        lotes.push({
            nome: nome,
            quantidade: qtd,
            preco: preco,
            genero: linha.querySelector('[name="lote-genero"]').value.trim()
        });
    });
    return lotes;
}

async function carregarMeusEventos() {
    try {
        MEUS_EVENTOS = await chamarApi("/api/eventos/mine", { comToken: true });
        const corpo = document.getElementById("corpo-meus-eventos");
        if (!MEUS_EVENTOS.length) {
            corpo.innerHTML = '<tr><td colspan="4">Nenhum evento seu ainda.</td></tr>';
            return;
        }
        corpo.innerHTML = MEUS_EVENTOS.map(function (ev) {
            const qtd = (ev.lotes || []).length;
            const ver = "evento.html?id=" + encodeURIComponent(ev.id);
            const editar = "editar-evento.html?id=" + encodeURIComponent(ev.id);
            return "<tr><td>" + esc(ev.titulo) + "</td>" +
                "<td>" + esc(formatarDataHora(ev.data_evento)) + "</td>" +
                "<td>" + esc(qtd) + "</td>" +
                '<td><a href="' + ver + '" class="botao">Ver</a> ' +
                '<a href="' + editar + '" class="botao">Editar</a></td></tr>';
        }).join("");
    } catch (err) {
        dizer("retorno-eventos-vendedor", err.message, false);
    }
}

async function initConta() {
    mostrarAreasLogadas();
    document.getElementById("form-login").addEventListener("submit", async function (e) {
        e.preventDefault();
        try {
            const dados = await chamarApi("/api/auth/login", {
                metodo: "POST",
                corpo: {
                    email: document.getElementById("login-email").value.trim(),
                    senha: document.getElementById("login-senha").value
                }
            });
            guardarSessao(dados.token, {
                id: dados.id, nome: dados.nome, email: dados.email, role: dados.role
            });
            dizer("retorno-login", "Bem-vindo(a), " + dados.nome + "!", true);
            mostrarAreasLogadas();
        } catch (err) {
            dizer("retorno-login", err.message, false);
        }
    });
    document.getElementById("botao-sair").addEventListener("click", function () {
        sair();
        mostrarAreasLogadas();
        dizer("retorno-login", " ", true);
    });
    document.getElementById("form-ingressos").addEventListener("submit", async function (e) {
        e.preventDefault();
        const email = document.getElementById("busca-email").value.trim();
        try {
            const ingressos = await chamarApi("/api/ingressos?email=" + encodeURIComponent(email));
            let mapa = {};
            try {
                mapa = (await mapaLotes()).mapa;
            } catch (e2) {
                mapa = {};
            }
            const lista = document.getElementById("lista-ingressos");
            if (!ingressos.length) {
                lista.innerHTML = "";
                dizer("retorno-ingressos", "Nenhum ingresso para este e-mail.", false);
                return;
            }
            const primeiro = ingressos[0];
            document.getElementById("perfil-conteudo").textContent =
                "Titular: " + primeiro.nome_titular + " — " + primeiro.email_titular;
            lista.innerHTML = ingressos.map(function (ing) {
                const ref = mapa[ing.lote_id] || {};
                const titulo = ref.evento ? ref.evento.titulo : "Evento";
                const lote = ref.lote ? ref.lote.nome : "-";
                return '<div class="ingresso"><p><b>' + esc(titulo) + "</b> - " +
                    esc(lote) + "</p>" +
                    '<div class="qr">' + esc(ing.qr_hash) + "</div>" +
                    "<p>Status: " + esc(ing.status_acesso) + "</p></div>";
            }).join("");
            dizer("retorno-ingressos", ingressos.length + " ingresso(s) encontrado(s).", true);
        } catch (err) {
            dizer("retorno-ingressos", err.message, false);
        }
    });
    document.getElementById("form-trocar-senha").addEventListener("submit", async function (e) {
        e.preventDefault();
        const nova = document.getElementById("senha-nova").value;
        const confirma = document.getElementById("senha-confirma").value;
        if (nova !== confirma) {
            dizer("retorno-senha", "A nova senha e a confirmação estão diferentes.", false);
            return;
        }
        try {
            await chamarApi("/api/auth/senha", {
                metodo: "POST",
                comToken: true,
                corpo: {
                    senha_atual: document.getElementById("senha-atual").value,
                    senha_nova: nova
                }
            });
            dizer("retorno-senha", "Senha trocada com sucesso!", true);
            e.target.reset();
        } catch (err) {
            dizer("retorno-senha", err.message, false);
        }
    });
    document.getElementById("form-cadastro").addEventListener("submit", async function (e) {
        e.preventDefault();
        try {
            const dados = await chamarApi("/api/auth/cadastro", {
                metodo: "POST",
                corpo: {
                    nome: document.getElementById("cad-nome").value.trim(),
                    email: document.getElementById("cad-email").value.trim(),
                    cpf: document.getElementById("cad-cpf").value.trim(),
                    data_nascimento: document.getElementById("cad-nascimento").value,
                    senha: document.getElementById("cad-senha").value
                }
            });
            guardarSessao(dados.token, {
                id: dados.id, nome: dados.nome, email: dados.email, role: dados.role
            });
            dizer("retorno-cadastro", "Conta criada! Bem-vindo, " + dados.nome + "!", true);
            e.target.reset();
            mostrarAreasLogadas();
        } catch (err) {
            dizer("retorno-cadastro", err.message, false);
        }
    });
}


async function initMeusEventos() {
    const perfil = pegarPerfil();
    if (!pegarToken() || !perfil || perfil.role !== "VENDEDOR") {
        document.getElementById("conteudo-meuseventos").style.display = "none";
        dizer("aviso-meuseventos", "Acesso restrito. Entre como VENDEDOR na pagina Minha Conta.", false);
        return;
    }
    dizer("aviso-meuseventos", "Logado como " + perfil.nome + ".", true);
    document.getElementById("secao-vendas-aprovar").style.display = "block";
    carregarMeusEventos();
    carregarVendas();
    document.getElementById("corpo-vendas").addEventListener("click", async function (e) {
        const botao = e.target.closest ? e.target.closest("button[data-acao]") : null;
        if (!botao) return;
        const id = botao.getAttribute("data-id");
        const acao = botao.getAttribute("data-acao");
        try {
            await chamarApi("/api/vendas/" + encodeURIComponent(id) + "/" + acao, {
                metodo: "POST", comToken: true
            });
            dizer("retorno-vendedor", "Venda " + acao + " com sucesso!", true);
            carregarVendas();
        } catch (err) {
            dizer("retorno-vendedor", err.message, false);
        }
    });
}


async function initCriarEvento() {
    const perfil = pegarPerfil();
    if (!pegarToken() || !perfil || perfil.role !== "VENDEDOR") {
        document.getElementById("conteudo-criar").style.display = "none";
        dizer("aviso-criar", "Acesso restrito. Entre como VENDEDOR na pagina Minha Conta.", false);
        return;
    }
    dizer("aviso-criar", "Logado como " + perfil.nome + ".", true);
    limparFormEvento();
    document.getElementById("botao-lote").addEventListener("click", function () {
        const lista = document.getElementById("lista-lotes-form");
        lista.insertAdjacentHTML("beforeend", linhaLoteHtml());
    });
    document.getElementById("form-evento").addEventListener("submit", async function (e) {
        e.preventDefault();
        const corpo = {
            titulo: document.getElementById("evento-titulo").value.trim(),
            data_evento: document.getElementById("evento-data").value,
            local: document.getElementById("evento-local").value.trim(),
            descricao: document.getElementById("evento-descricao").value.trim(),
            idade_minima: document.getElementById("evento-idade").value || 0,
            capacidade_total: document.getElementById("evento-capacidade").value || null,
            foto_url: document.getElementById("evento-foto").value.trim()
        };
        try {
            corpo.lotes = lerLotesForm();
            await chamarApi("/api/eventos", {
                metodo: "POST", comToken: true, corpo: corpo
            });
            dizer("retorno-eventos-vendedor", "Evento cadastrado! Veja em Meus eventos.", true);
            limparFormEvento();
        } catch (err) {
            dizer("retorno-eventos-vendedor", err.message, false);
        }
    });
}


var EVENTO_ID_EDICAO = "";
var EVENTO_EDICAO = null;

function preencherEdicao(ev) {
    document.getElementById("ed-titulo").value = ev.titulo || "";
    document.getElementById("ed-data").value = paraDataLocal(ev.data_evento);
    document.getElementById("ed-local").value = ev.local || "";
    document.getElementById("ed-descricao").value = ev.descricao || "";
    document.getElementById("ed-idade").value = ev.idade_minima || 0;
    document.getElementById("ed-capacidade").value = ev.capacidade_total || "";
    document.getElementById("ed-foto").value = ev.foto_url || "";
}

function desenharLotes() {
    const corpo = document.getElementById("corpo-lotes-edicao");
    const lotes = (EVENTO_EDICAO && EVENTO_EDICAO.lotes) || [];
    if (!lotes.length) {
        corpo.innerHTML = '<tr><td colspan="6">Sem lotes. Adicione o primeiro abaixo.</td></tr>';
        return;
    }
    corpo.innerHTML = lotes.map(function (lote) {
        return "<tr><td>" + esc(lote.nome) + "</td>" +
            "<td>" + esc(moeda(lote.preco)) + "</td>" +
            "<td>" + esc(lote.quantidade_total) + "</td>" +
            "<td>" + esc(lote.quantidade_disponivel) + "</td>" +
            "<td>" + (lote.ativo ? "Sim" : "Nao") + "</td>" +
            '<td><button type="button" class="botao" data-lote-editar="' +
            esc(lote.id) + '">Editar</button> ' +
            '<button type="button" class="botao" data-lote-remover="' +
            esc(lote.id) + '">Remover</button></td></tr>';
    }).join("");
}

function limparFormLote() {
    document.getElementById("lote-id").value = "";
    document.getElementById("form-lote").reset();
    document.getElementById("lote-ativo").checked = true;
    document.getElementById("titulo-form-lote").textContent = "Adicionar lote";
    document.getElementById("campo-lote-ativo").style.display = "none";
    document.getElementById("botao-cancelar-lote").style.display = "none";
}

async function recarregarEdicao() {
    const dados = await chamarApi("/api/eventos/mine", { comToken: true });
    EVENTO_EDICAO = null;
    dados.forEach(function (ev) { if (ev.id === EVENTO_ID_EDICAO) EVENTO_EDICAO = ev; });
    if (!EVENTO_EDICAO) throw new Error("Evento não encontrado ou sem permissão.");
    preencherEdicao(EVENTO_EDICAO);
    desenharLotes();
}

async function initEditarEvento() {
    const perfil = pegarPerfil();
    if (!pegarToken() || !perfil || perfil.role !== "VENDEDOR") {
        document.getElementById("conteudo-editar").style.display = "none";
        dizer("aviso-editar", "Acesso restrito. Entre como VENDEDOR na pagina Minha Conta.", false);
        return;
    }
    EVENTO_ID_EDICAO = lerParam("id");
    if (!EVENTO_ID_EDICAO) {
        document.getElementById("conteudo-editar").style.display = "none";
        dizer("aviso-editar", "Escolha um evento em Meus eventos para editar.", false);
        return;
    }
    dizer("aviso-editar", "Logado como " + perfil.nome + ".", true);
    try {
        await recarregarEdicao();
    } catch (err) {
        document.getElementById("conteudo-editar").style.display = "none";
        dizer("aviso-editar", err.message, false);
        return;
    }
    document.getElementById("secao-lotes-edicao").style.display = "block";
    limparFormLote();
    document.getElementById("form-edicao").addEventListener("submit", async function (e) {
        e.preventDefault();
        const corpo = {
            titulo: document.getElementById("ed-titulo").value.trim(),
            data_evento: document.getElementById("ed-data").value,
            local: document.getElementById("ed-local").value.trim(),
            descricao: document.getElementById("ed-descricao").value.trim(),
            idade_minima: document.getElementById("ed-idade").value || 0,
            capacidade_total: document.getElementById("ed-capacidade").value || null,
            foto_url: document.getElementById("ed-foto").value.trim()
        };
        try {
            await chamarApi("/api/eventos/" + encodeURIComponent(EVENTO_ID_EDICAO), {
                metodo: "PUT", comToken: true, corpo: corpo
            });
            dizer("retorno-edicao", "Evento atualizado!", true);
            await recarregarEdicao();
        } catch (err) {
            dizer("retorno-edicao", err.message, false);
        }
    });
    document.getElementById("corpo-lotes-edicao").addEventListener("click", async function (e) {
        const botao = e.target.closest ? e.target.closest("button") : null;
        if (!botao) return;
        const idEditar = botao.getAttribute("data-lote-editar");
        const idRemover = botao.getAttribute("data-lote-remover");
        if (idEditar) {
            let lote = null;
            (EVENTO_EDICAO.lotes || []).forEach(function (l) { if (l.id === idEditar) lote = l; });
            if (!lote) return;
            document.getElementById("lote-id").value = lote.id;
            document.getElementById("lote-nome").value = lote.nome || "";
            document.getElementById("lote-qtd").value = lote.quantidade_total || "";
            document.getElementById("lote-preco").value = lote.preco;
            document.getElementById("lote-genero").value = lote.genero || "";
            document.getElementById("lote-ativo").checked = !!lote.ativo;
            document.getElementById("titulo-form-lote").textContent = "Editar lote";
            document.getElementById("campo-lote-ativo").style.display = "block";
            document.getElementById("botao-cancelar-lote").style.display = "inline";
            return;
        }
        if (idRemover) {
            if (!confirm("Remover este lote? Só é possível se ainda não houver vendas nele.")) return;
            try {
                await chamarApi("/api/lotes/" + encodeURIComponent(idRemover), {
                    metodo: "DELETE", comToken: true
                });
                dizer("retorno-lotes", "Lote removido!", true);
                limparFormLote();
                await recarregarEdicao();
            } catch (err) {
                dizer("retorno-lotes", err.message, false);
            }
        }
    });
    document.getElementById("form-lote").addEventListener("submit", async function (e) {
        e.preventDefault();
        const id = document.getElementById("lote-id").value;
        const nome = document.getElementById("lote-nome").value.trim();
        const qtd = parseInt(document.getElementById("lote-qtd").value, 10);
        const preco = normalizarPreco(document.getElementById("lote-preco").value);
        const genero = document.getElementById("lote-genero").value.trim();
        if (!(qtd > 0)) {
            dizer("retorno-lotes", "Informe uma quantidade total maior que zero.", false);
            return;
        }
        if (preco === null) {
            dizer("retorno-lotes", "Informe um valor maior que zero, exemplo: 80,00.", false);
            return;
        }
        try {
            if (id) {
                await chamarApi("/api/lotes/" + encodeURIComponent(id), {
                    metodo: "PUT", comToken: true,
                    corpo: {
                        nome: nome,
                        preco: preco,
                        genero: genero,
                        ativo: document.getElementById("lote-ativo").checked,
                        quantidade_total: qtd
                    }
                });
                dizer("retorno-lotes", "Lote atualizado!", true);
            } else {
                await chamarApi("/api/eventos/" + encodeURIComponent(EVENTO_ID_EDICAO) + "/lotes", {
                    metodo: "POST", comToken: true,
                    corpo: { nome: nome, quantidade: qtd, preco: preco, genero: genero }
                });
                dizer("retorno-lotes", "Lote adicionado!", true);
            }
            limparFormLote();
            await recarregarEdicao();
        } catch (err) {
            dizer("retorno-lotes", err.message, false);
        }
    });
    document.getElementById("botao-cancelar-lote").addEventListener("click", function () {
        limparFormLote();
    });
}


async function carregarDuvidas() {
    try {
        const duvidas = await chamarApi("/api/admin/duvidas", { comToken: true });
        const corpo = document.getElementById("corpo-duvidas");
        if (!duvidas.length) {
            corpo.innerHTML = '<tr><td colspan="5">Nenhuma duvida recebida.</td></tr>';
            return;
        }
        corpo.innerHTML = duvidas.map(function (d) {
            const rotulo = d.lida ? "Pendente" : "Lida";
            return "<tr><td>" + esc(formatarDataHora(d.created_at)) + "</td>" +
                "<td>" + esc(d.email) + "</td>" +
                "<td>" + esc(d.pergunta) + "</td>" +
                "<td>" + (d.lida ? "Lida" : "Pendente") + "</td>" +
                '<td><button type="button" class="botao" data-duvida="' +
                esc(d.id) + '" data-lida="' + (d.lida ? "0" : "1") + '">' +
                rotulo + "</button></td></tr>";
        }).join("");
    } catch (err) {
        dizer("retorno-duvidas", err.message, false);
    }
}

async function initDuvidas() {
    const perfil = pegarPerfil();
    if (!pegarToken() || !perfil || perfil.role !== "ADMIN") {
        document.getElementById("conteudo-duvidas").style.display = "none";
        dizer("aviso-duvidas", "Acesso restrito. Entre como ADMIN na pagina Minha Conta.", false);
        return;
    }
    dizer("aviso-duvidas", "Logado como " + perfil.nome + ".", true);
    carregarDuvidas();
    document.getElementById("corpo-duvidas").addEventListener("click", async function (e) {
        const botao = e.target.closest ? e.target.closest("button[data-duvida]") : null;
        if (!botao) return;
        try {
            await chamarApi("/api/admin/duvidas/" + encodeURIComponent(botao.getAttribute("data-duvida")), {
                metodo: "PATCH", comToken: true,
                corpo: { lida: botao.getAttribute("data-lida") === "1" }
            });
            dizer("retorno-duvidas", "Estado atualizado!", true);
            carregarDuvidas();
        } catch (err) {
            dizer("retorno-duvidas", err.message, false);
        }
    });
}

async function carregarUsuarios() {
    const role = document.getElementById("filtro-role").value;
    try {
        const usuarios = await chamarApi("/api/admin/usuarios?role=" + encodeURIComponent(role), {
            comToken: true
        });
        const corpo = document.getElementById("corpo-usuarios");
        if (!usuarios.length) {
            corpo.innerHTML = '<tr><td colspan="7">Nenhum usuário.</td></tr>';
        } else {
            corpo.innerHTML = usuarios.map(function (u) {
                const acao = u.ativo ? "bloquear" : "desbloquear";
                const rotulo = u.ativo ? "Bloquear" : "Desbloquear";
                const comissao = (u.comissao === null || u.comissao === undefined) ? "-" : u.comissao;
                return "<tr><td>" + esc(u.nome) + "</td><td>" + esc(u.email) + "</td>" +
                    "<td>" + esc(u.codigo_vendedor || "-") + "</td>" +
                    "<td>" + esc(comissao) + "</td>" +
                    "<td>" + esc(u.empresa || "-") + "</td>" +
                    "<td>" + (u.ativo ? "Sim" : "Nao") + "</td>" +
                    '<td><button type="button" class="botao" data-acao="' + acao +
                    '" data-id="' + esc(u.id) + '">' + rotulo + "</button></td></tr>";
            }).join("");
        }
        const opcoes = usuarios.map(function (u) {
            return '<option value="' + esc(u.id) + '">' + esc(u.nome) +
                " (" + esc(u.role) + ")</option>";
        }).join("");
        document.getElementById("selecao-comissao").innerHTML = opcoes;
        document.getElementById("selecao-senha").innerHTML = opcoes;
    } catch (err) {
        dizer("retorno-admin", err.message, false);
    }
}

async function initAdmin() {
    const perfil = pegarPerfil();
    if (!pegarToken() || !perfil || perfil.role !== "ADMIN") {
        document.getElementById("conteudo-admin").style.display = "none";
        dizer("aviso-admin", "Acesso restrito. Entre como ADMIN na pagina Minha Conta.", false);
        return;
    }
    dizer("aviso-admin", "Logado como " + perfil.nome + ".", true);
    await carregarUsuarios();
    document.getElementById("filtro-role").addEventListener("change", carregarUsuarios);
    document.getElementById("corpo-usuarios").addEventListener("click", async function (e) {
        const botao = e.target.closest ? e.target.closest("button[data-acao]") : null;
        if (!botao) return;
        const id = botao.getAttribute("data-id");
        const ativo = botao.getAttribute("data-acao") === "desbloquear";
        try {
            await chamarApi("/api/admin/usuarios/" + encodeURIComponent(id), {
                metodo: "PATCH", comToken: true, corpo: { ativo: ativo }
            });
            dizer("retorno-admin", ativo ? "Usuário desbloqueado!" : "Usuário bloqueado!", true);
            carregarUsuarios();
        } catch (err) {
            dizer("retorno-admin", err.message, false);
        }
    });
    document.getElementById("form-criar").addEventListener("submit", async function (e) {
        e.preventDefault();
        const corpo = {
            nome: document.getElementById("novo-nome").value.trim(),
            email: document.getElementById("novo-email").value.trim(),
            cpf: document.getElementById("novo-cpf").value.trim(),
            senha: document.getElementById("nova-senha").value,
            role: document.getElementById("novo-role").value,
            codigo_vendedor: document.getElementById("novo-codigo").value.trim(),
            empresa: document.getElementById("nova-empresa").value.trim()
        };
        const comissao = document.getElementById("nova-comissao").value;
        if (comissao !== "") corpo.comissao = Number(comissao);
        try {
            await chamarApi("/api/admin/usuarios", { metodo: "POST", comToken: true, corpo: corpo });
            dizer("retorno-admin", "Usuário criado!", true);
            e.target.reset();
            carregarUsuarios();
        } catch (err) {
            dizer("retorno-admin", err.message, false);
        }
    });
    document.getElementById("form-comissao").addEventListener("submit", async function (e) {
        e.preventDefault();
        const id = document.getElementById("selecao-comissao").value;
        try {
            await chamarApi("/api/admin/usuarios/" + encodeURIComponent(id), {
                metodo: "PATCH", comToken: true,
                corpo: { comissao: Number(document.getElementById("valor-comissao").value) }
            });
            dizer("retorno-admin", "Comissão atualizada!", true);
            carregarUsuarios();
        } catch (err) {
            dizer("retorno-admin", err.message, false);
        }
    });
    document.getElementById("form-senha").addEventListener("submit", async function (e) {
        e.preventDefault();
        const id = document.getElementById("selecao-senha").value;
        try {
            await chamarApi("/api/admin/usuarios/" + encodeURIComponent(id) + "/senha", {
                metodo: "POST", comToken: true,
                corpo: { senha: document.getElementById("valor-senha").value }
            });
            dizer("retorno-admin", "Senha redefinida!", true);
            e.target.reset();
            carregarUsuarios();
        } catch (err) {
            dizer("retorno-admin", err.message, false);
        }
    });
}


async function initPortaria() {
    const perfil = pegarPerfil();
    if (!pegarToken() || !perfil || perfil.role !== "VALIDADOR") {
        document.getElementById("conteudo-portaria").style.display = "none";
        dizer("aviso-portaria", "Acesso restrito. Entre como portaria na pagina Minha Conta.", false);
        return;
    }
    dizer("aviso-portaria", "Logado como " + perfil.nome + ".", true);
    document.getElementById("form-checkin").addEventListener("submit", async function (e) {
        e.preventDefault();
        const qr = document.getElementById("campo-qr").value.trim();
        try {
            const ing = await chamarApi("/api/checkin", {
                metodo: "POST", comToken: true, corpo: { qr_hash: qr }
            });
            let extra = "";
            try {
                const dados = await mapaLotes();
                const ref = dados.mapa[ing.lote_id] || {};
                if (ref.evento) extra = " (" + ref.evento.titulo + " — " +
                    (ref.lote ? ref.lote.nome : "") + ")";
            } catch (e2) {
                extra = "";
            }
            document.getElementById("resultado-checkin").textContent =
                "ENTRADA LIBERADA: " + ing.nome_titular + extra + ".";
            dizer("retorno-portaria", "Check-in registrado as " +
                formatarDataHora(ing.data_checkin) + ".", true);
            document.getElementById("campo-qr").value = "";
        } catch (err) {
            document.getElementById("resultado-checkin").textContent = "";
            dizer("retorno-portaria", err.message, false);
        }
    });
}


document.addEventListener("DOMContentLoaded", function () {
    const pagina = (document.body.getAttribute("data-pagina") || "").toLowerCase();
    if (pagina === "index") initIndex();
    else if (pagina === "evento") initEvento();
    else if (pagina === "compra") initCompra();
    else if (pagina === "conta") initConta();
    else if (pagina === "admin") initAdmin();
    else if (pagina === "portaria") initPortaria();
    else if (pagina === "duvidas") initDuvidas();
    else if (pagina === "meuseventos") initMeusEventos();
    else if (pagina === "criarevento") initCriarEvento();
    else if (pagina === "editarevento") initEditarEvento();
});
