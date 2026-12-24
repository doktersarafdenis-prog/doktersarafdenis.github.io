(function () {
    var tabs = Array.prototype.slice.call(document.querySelectorAll("[role='tab']"));
    var panels = Array.prototype.slice.call(document.querySelectorAll("[role='tabpanel']"));

    function activate(id, focusTab) {
        tabs.forEach(function (tab) {
            var selected = tab.getAttribute("aria-controls") === id;
            tab.setAttribute("aria-selected", selected ? "true" : "false");
            tab.tabIndex = selected ? 0 : -1;
            if (selected && focusTab) tab.focus();
        });

        panels.forEach(function (panel) {
            var active = panel.id === id;
            panel.hidden = !active;
            var frame = panel.querySelector("iframe");
            if (!frame) return;
            if (active) {
                if (!frame.getAttribute("src")) {
                    frame.setAttribute("src", frame.getAttribute("data-src"));
                }
            } else if (frame.getAttribute("src")) {
                frame.removeAttribute("src");
            }
        });
    }

    tabs.forEach(function (tab, index) {
        tab.addEventListener("click", function () {
            activate(tab.getAttribute("aria-controls"), false);
        });

        tab.addEventListener("keydown", function (event) {
            var next = index;
            if (event.key === "ArrowRight" || event.key === "ArrowDown") next = (index + 1) % tabs.length;
            else if (event.key === "ArrowLeft" || event.key === "ArrowUp") next = (index - 1 + tabs.length) % tabs.length;
            else if (event.key === "Home") next = 0;
            else if (event.key === "End") next = tabs.length - 1;
            else return;
            event.preventDefault();
            activate(tabs[next].getAttribute("aria-controls"), true);
        });
    });

    var initial = tabs.filter(function (tab) {
        return tab.getAttribute("aria-selected") === "true";
    })[0] || tabs[0];

    if (initial) activate(initial.getAttribute("aria-controls"), false);
})();
