/* P6: observabilidade mínima de INP para páginas públicas de leitura. */
(function () {
    'use strict';

    if (!window.PerformanceObserver || !window.location) return;

    var SLOW_INTERACTION_MS = 200;
    var maxInteraction = 0;
    var observer;

    function publicRoute() {
        return window.location.pathname || '/';
    }

    function report() {
        if (!maxInteraction) return;

        var event = {
            event: 'm4_inp_slow',
            metric_name: 'INP',
            metric_value: Math.round(maxInteraction),
            route: publicRoute()
        };

        // O GTM existente decide se e quando o evento será coletado, conforme
        // a configuração de consentimento do container. Nenhum dado pessoal é enviado.
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push(event);
        maxInteraction = 0;
    }

    try {
        observer = new PerformanceObserver(function (list) {
            list.getEntries().forEach(function (entry) {
                if (entry.duration > maxInteraction && entry.duration >= SLOW_INTERACTION_MS) {
                    maxInteraction = entry.duration;
                }
            });
        });
        observer.observe({type: 'event', buffered: true, durationThreshold: 40});
    } catch (error) {
        return;
    }

    window.addEventListener('pagehide', report, {once: true, passive: true});
})();
