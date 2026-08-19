(function () {
  const websiteSelect = document.getElementById("website-select");
  const periodSelect = document.getElementById("period-select");
  if (!websiteSelect) return; // pas de site suivi -> rien à charger

  const DEVICE_LABELS = { mobile: "Mobile", desktop: "Desktop", tablet: "Tablette", other: "Autre" };
  const COLORS = ["#1F3864", "#2E75B6", "#B08252", "#2E9E6B", "#C0392B", "#8E44AD"];

  let charts = {};

  function api(path, params) {
    const url = new URL(path, window.location.origin);
    Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v));
    return fetch(url, { credentials: "same-origin" }).then((r) => r.json());
  }

  function destroyChart(key) {
    if (charts[key]) {
      charts[key].destroy();
      delete charts[key];
    }
  }

  function renderKpis(website, days) {
    api("/api/stats/summary/", { website, days }).then((data) => {
      document.getElementById("kpi-visitors").textContent = data.total_visitors ?? "0";
      document.getElementById("kpi-pageviews").textContent = data.total_page_views ?? "0";
      document.getElementById("kpi-duration").textContent = (data.avg_duration_seconds ?? 0) + "s";
      document.getElementById("kpi-mobile").textContent = data.mobile_pct ?? 0;
      document.getElementById("kpi-desktop").textContent = data.desktop_pct ?? 0;
    });
  }

  function renderVisitsPerDay(website, days) {
    api("/api/stats/visits-per-day/", { website, days }).then((data) => {
      destroyChart("visitsPerDay");
      const ctx = document.getElementById("chart-visits-per-day");
      charts.visitsPerDay = new Chart(ctx, {
        type: "line",
        data: {
          labels: data.labels,
          datasets: [{
            label: "Visiteurs",
            data: data.values,
            borderColor: "#2E75B6",
            backgroundColor: "rgba(46,117,182,0.12)",
            fill: true,
            tension: 0.3,
            pointRadius: 3,
          }],
        },
        options: {
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
        },
      });
    });
  }

  function renderDevices(website, days) {
    api("/api/stats/devices/", { website, days }).then((data) => {
      destroyChart("devices");
      const ctx = document.getElementById("chart-devices");
      charts.devices = new Chart(ctx, {
        type: "doughnut",
        data: {
          labels: data.labels.map((l) => DEVICE_LABELS[l] || l),
          datasets: [{ data: data.values, backgroundColor: COLORS }],
        },
        options: { plugins: { legend: { position: "bottom" } } },
      });
    });
  }

  function renderBrowsers(website, days) {
    api("/api/stats/browsers/", { website, days }).then((data) => {
      destroyChart("browsers");
      const ctx = document.getElementById("chart-browsers");
      charts.browsers = new Chart(ctx, {
        type: "bar",
        data: {
          labels: data.labels,
          datasets: [{ label: "Visiteurs", data: data.values, backgroundColor: "#1F3864" }],
        },
        options: {
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
        },
      });
    });
  }

  function renderTopPages(website, days) {
    api("/api/stats/top-pages/", { website, days }).then((data) => {
      destroyChart("topPages");
      const ctx = document.getElementById("chart-top-pages");
      charts.topPages = new Chart(ctx, {
        type: "bar",
        data: {
          labels: data.labels,
          datasets: [{ label: "Pages vues", data: data.values, backgroundColor: "#B08252" }],
        },
        options: {
          indexAxis: "y",
          plugins: { legend: { display: false } },
          scales: { x: { beginAtZero: true, ticks: { precision: 0 } } },
        },
      });
    });
  }

  function renderAnomaly(website) {
    const banner = document.getElementById("anomaly-banner");
    const msgEl = document.getElementById("anomaly-message");
    if (!banner) return;

    api("/api/stats/anomaly/", { website }).then((data) => {
      banner.classList.remove("d-none", "level-hausse", "level-baisse", "level-stable");
      if (data.level === "indisponible") {
        banner.classList.add("d-none");
        return;
      }
      banner.classList.add("level-" + data.level);
      msgEl.textContent = data.message;
    });
  }

  function refreshAll() {
    const website = websiteSelect.value;
    const days = periodSelect.value;
    if (!website) return;
    renderKpis(website, days);
    renderVisitsPerDay(website, days);
    renderDevices(website, days);
    renderBrowsers(website, days);
    renderTopPages(website, days);
    renderAnomaly(website);
  }

  websiteSelect.addEventListener("change", refreshAll);
  periodSelect.addEventListener("change", refreshAll);
  refreshAll();
})();
