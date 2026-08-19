/**
 * Smart Web Analytics - script de tracking client (MVP Semaine 1)
 *
 * À insérer dans le site du client :
 *   <script src="https://<serveur>/static/tracker/tracker.js"
 *           data-tracking-key="<TRACKING_KEY_DU_SITE>"></script>
 */
(function () {
  var scriptTag = document.currentScript;
  var trackingKey = scriptTag.getAttribute("data-tracking-key");
  var endpoint = scriptTag.src.replace(/\/static\/.*$/, "") + "/api/track/";
  var startTime = Date.now();

  function detectDevice() {
    var ua = navigator.userAgent;
    if (/tablet|ipad/i.test(ua)) return "tablet";
    if (/mobile|android|iphone/i.test(ua)) return "mobile";
    return "desktop";
  }

  function detectBrowser() {
    var ua = navigator.userAgent;
    if (ua.indexOf("Chrome") > -1) return "Chrome";
    if (ua.indexOf("Firefox") > -1) return "Firefox";
    if (ua.indexOf("Safari") > -1) return "Safari";
    return "Autre";
  }

  function sendEvent() {
    var payload = {
      tracking_key: trackingKey,
      page: window.location.pathname,
      browser: detectBrowser(),
      device: detectDevice(),
      duration: Math.round((Date.now() - startTime) / 1000),
    };

    // Content-Type "text/plain" = requête "simple" pour le navigateur :
    // pas de vérification CORS préalable (OPTIONS) avant le vrai POST.
    // C'est indispensable ici car sendBeacon() est appelé au moment où la
    // page se ferme, et une requête pré-vérifiée n'a pas toujours le temps
    // d'aboutir avant que le navigateur ne coupe la connexion.
    var blob = new Blob([JSON.stringify(payload)], { type: "text/plain" });

    if (navigator.sendBeacon) {
      navigator.sendBeacon(endpoint, blob);
    } else {
      fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "text/plain" },
        body: JSON.stringify(payload),
        keepalive: true,
      });
    }
  }

  // "pagehide" est plus fiable que "beforeunload" sur mobile et sur les
  // navigateurs modernes (Chrome notamment) pour ce type d'envoi.
  window.addEventListener("pagehide", sendEvent);
  window.addEventListener("beforeunload", sendEvent);
})();
