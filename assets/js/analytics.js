(function () {
    var ENDPOINT = "https://doktersarafdenis.goatcounter.com/count";
    var EVENTS = {
        whatsapp: { path: "click/whatsapp", title: "Klik WhatsApp" },
        "cek-mandiri": { path: "click/cek-mandiri", title: "Klik Cek Mandiri" }
    };

    function sendFallback(ev) {
        var url = ENDPOINT +
            "?p=" + encodeURIComponent(ev.path) +
            "&t=" + encodeURIComponent(ev.title) +
            "&e=true" +
            "&s=" + encodeURIComponent(String((window.screen && window.screen.width) || "")) +
            "&rnd=" + encodeURIComponent(Math.random().toString(36).slice(2, 7));
        try {
            if (navigator.sendBeacon && navigator.sendBeacon(url)) return;
        } catch (err) {}
        var img = new Image();
        img.src = url;
    }

    function track(name) {
        var ev = EVENTS[name];
        if (!ev) return;
        if (window.goatcounter && typeof window.goatcounter.count === "function") {
            window.goatcounter.count({
                path: ev.path,
                title: ev.title,
                event: true
            });
            return;
        }
        sendFallback(ev);
    }

    function onActivate(event) {
        if (event.type === "auxclick" && event.button !== 1) return;
        var target = event.target;
        if (!target || typeof target.closest !== "function") return;
        var el = target.closest("[data-track]");
        if (!el) return;
        track(el.getAttribute("data-track"));
    }

    document.addEventListener("click", onActivate, true);
    document.addEventListener("auxclick", onActivate, true);
})();
