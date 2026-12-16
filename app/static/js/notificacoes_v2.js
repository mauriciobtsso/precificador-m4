// Painel de notificações V2: módulo isolado por página.
(function() {
    const tabela = document.querySelector("#tabelaNotificacoes tbody");
    const form = document.querySelector("#filtrosForm");
    const btnReload = document.querySelector("#btnReload");
    if (!tabela || !form || !btnReload) return;

    let carregarController = null;
    let marcarController = null;

    const criarCelula = function(texto, className) {
        const cell = document.createElement("td");
        if (className) cell.className = className;
        cell.textContent = texto || "-";
        return cell;
    };

    const criarBadge = function(texto, className) {
        const badge = document.createElement("span");
        badge.className = "badge badge-notif " + className;
        badge.textContent = texto;
        return badge;
    };

    const mostrarEstado = function(texto, icone) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");
        cell.colSpan = 6;
        cell.className = "text-center py-5 text-muted";
        cell.setAttribute("role", "status");
        cell.setAttribute("aria-live", "polite");
        if (icone) {
            const icon = document.createElement("i");
            icon.className = "fas " + icone + " d-block mb-2 fa-2x";
            icon.setAttribute("aria-hidden", "true");
            cell.appendChild(icon);
        }
        cell.appendChild(document.createTextNode(texto));
        row.appendChild(cell);
        tabela.replaceChildren(row);
    };

    const mostrarCarregando = function() {
        tabela.setAttribute("aria-busy", "true");
        mostrarEstado("Carregando...", "fa-spinner fa-spin");
    };

    const renderizarTabela = function(notificacoes) {
        if (!Array.isArray(notificacoes) || notificacoes.length === 0) {
            mostrarEstado("Nenhuma notificação encontrada.", "fa-bell-slash");
            tabela.setAttribute("aria-busy", "false");
            return;
        }

        const fragment = document.createDocumentFragment();
        notificacoes.forEach(function(notificacao) {
            const lida = notificacao.status === "lido";
            const row = document.createElement("tr");
            row.className = lida ? "notif-row-read" : "notif-row-unread";
            row.dataset.id = notificacao.id;

            row.append(
                criarCelula(notificacao.data_envio, "text-nowrap"),
                criarCelula(notificacao.cliente_nome, "fw-bold")
            );

            const tipo = document.createElement("td");
            tipo.appendChild(criarBadge(notificacao.tipo, "bg-secondary bg-opacity-10 text-secondary text-uppercase"));
            row.appendChild(tipo);

            const mensagem = document.createElement("td");
            const mensagemTexto = notificacao.mensagem || "-";
            const mensagemSpan = document.createElement("span");
            mensagemSpan.className = "msg-truncate";
            mensagemSpan.title = mensagemTexto;
            mensagemSpan.textContent = mensagemTexto;
            mensagem.appendChild(mensagemSpan);
            row.appendChild(mensagem);

            const status = document.createElement("td");
            status.appendChild(criarBadge(lida ? "Lida" : "Pendente", lida ? "bg-light text-muted" : (notificacao.nivel === "alto" ? "bg-danger" : "bg-warning text-dark")));
            row.appendChild(status);

            const acoes = document.createElement("td");
            acoes.className = "text-center";
            if (lida) {
                const icon = document.createElement("i");
                icon.className = "fas fa-check-double text-success";
                icon.setAttribute("aria-hidden", "true");
                acoes.appendChild(icon);
            } else {
                const button = document.createElement("button");
                button.type = "button";
                button.className = "btn btn-sm btn-success btn-action-sm";
                button.setAttribute("aria-label", "Marcar notificação como lida");
                button.appendChild(document.createTextNode("Marcar como lida"));
                button.addEventListener("click", function() {
                    marcarComoLida(notificacao.id, row, status, acoes, button);
                });
                acoes.appendChild(button);
            }
            row.appendChild(acoes);
            fragment.appendChild(row);
        });
        tabela.replaceChildren(fragment);
        tabela.setAttribute("aria-busy", "false");
    };

    const atualizarSino = async function() {
        const badge = document.querySelector("#badgeNotificacoes");
        if (!badge) return;
        const response = await fetch("/notificacoes/api?status=enviado&per_page=1");
        if (!response.ok) throw new Error("Falha ao atualizar o contador (HTTP " + response.status + ")");
        const data = await response.json();
        const total = data.total || 0;
        badge.textContent = total;
        badge.classList.toggle("d-none", total === 0);
    };

    const carregarNotificacoes = async function() {
        if (carregarController) carregarController.abort();
        carregarController = new AbortController();
        const signal = carregarController.signal;
        mostrarCarregando();
        const params = new URLSearchParams();
        new FormData(form).forEach(function(value, key) {
            if (value) params.append(key, value);
        });

        try {
            const response = await fetch("/notificacoes/api?" + params.toString(), { signal: signal });
            if (!response.ok) throw new Error("Falha ao carregar notificações (HTTP " + response.status + ")");
            const data = await response.json();
            if (signal.aborted) return;
            renderizarTabela(data.data);
        } catch (error) {
            if (error.name !== "AbortError") {
                console.error("Erro ao carregar notificações:", error);
                mostrarEstado("Não foi possível carregar as notificações.");
                tabela.setAttribute("aria-busy", "false");
            }
        }
    };

    const marcarComoLida = async function(id, row, statusCell, actionsCell, button) {
        if (marcarController) marcarController.abort();
        marcarController = new AbortController();
        button.disabled = true;
        try {
            const response = await fetch("/notificacoes/api/" + encodeURIComponent(id) + "/lida", {
                method: "POST",
                signal: marcarController.signal
            });
            if (!response.ok) throw new Error("Falha ao marcar notificação (HTTP " + response.status + ")");
            row.className = "notif-row-read";
            statusCell.replaceChildren(criarBadge("Lida", "bg-light text-muted"));
            const icon = document.createElement("i");
            icon.className = "fas fa-check-double text-success";
            icon.setAttribute("aria-hidden", "true");
            actionsCell.replaceChildren(icon);
            await atualizarSino();
        } catch (error) {
            if (error.name !== "AbortError") {
                button.disabled = false;
                console.error("Erro ao marcar notificação:", error);
            }
        }
    };

    form.addEventListener("submit", function(event) {
        event.preventDefault();
        carregarNotificacoes();
    });
    btnReload.addEventListener("click", carregarNotificacoes);
    carregarNotificacoes();
})();
