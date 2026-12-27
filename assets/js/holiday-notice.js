(function () {
    var notice = document.getElementById("holiday-notice");
    if (!notice) return;

    var cutoff = Date.parse("2027-01-01T00:00:00+07:00");
    if (Date.now() < cutoff) {
        notice.hidden = false;
    }
})();
