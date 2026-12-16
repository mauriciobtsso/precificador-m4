// Busca global do dashboard V2: módulo isolado por página.
(function() {
    const input = document.getElementById("global-search-v2");
    const results = document.getElementById("search-results-v2");
    if (!input || !results) return;

    const iconByType = {
        cliente: "fa-user text-primary",
        arma: "fa-gun text-danger",
        municao: "fa-bullseye text-warning",
        produto: "fa-tag text-info"
    };
    let timer = null;
    let controller = null;

    const showEmptyState = function() {
        const empty = document.createElement("div");
        empty.className = "p-3 text-muted text-center x-small";
        empty.textContent = "Nada encontrado.";
        results.appendChild(empty);
    };

    const renderResults = function(data) {
        results.replaceChildren();
        if (!Array.isArray(data) || data.length === 0) {
            showEmptyState();
            return;
        }

        data.forEach(function(item) {
            const link = document.createElement("a");
            const icon = document.createElement("i");
            const content = document.createElement("div");
            const title = document.createElement("div");
            const subtitle = document.createElement("div");

            link.href = item.link || "#";
            link.className = "search-item-v2";
            icon.className = "fas " + (iconByType[item.tipo] || "fa-search");
            icon.setAttribute("aria-hidden", "true");
            title.className = "fw-bold";
            title.textContent = item.titulo || "";
            subtitle.className = "text-muted x-small";
            subtitle.textContent = item.subtitulo || "";

            content.append(title, subtitle);
            link.append(icon, content);
            results.appendChild(link);
        });
    };

    input.addEventListener("input", function() {
        if (timer) clearTimeout(timer);
        if (controller) controller.abort();

        const query = this.value.trim();
        if (query.length < 2) {
            results.style.display = "none";
            return;
        }

        timer = setTimeout(async function() {
            const requestController = new AbortController();
            controller = requestController;
            const url = "/dashboard/api/search?q=" + encodeURIComponent(query);

            try {
                const response = await fetch(url, { signal: requestController.signal });
                if (!response.ok) {
                    throw new Error("Falha na busca (HTTP " + response.status + ")");
                }
                const data = await response.json();
                if (controller !== requestController) return;
                renderResults(data);
                results.style.display = "block";
            } catch (error) {
                if (error.name !== "AbortError") {
                    console.error("Erro na busca global:", error);
                }
            }
        }, 300);
    });

    document.addEventListener("click", function(event) {
        if (!input.contains(event.target) && !results.contains(event.target)) {
            results.style.display = "none";
        }
    });
})();
