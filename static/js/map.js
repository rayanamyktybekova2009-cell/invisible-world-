/* Kyrgyzstan Interactive Accessibility Map powered by Leaflet + OpenStreetMap */
(function () {
  const KG_CENTER = [41.2044, 74.7661];
  const KG_ZOOM = 7;

  let map = null;
  let markersLayer = null;
  let pickMarker = null;
  let pickMode = false;
  let darkTiles = true;

  function makePinIcon(report) {
    let color = "#f59e0b"; // unverified
    let border = "2px dashed #ffffff";
    let shadow = "0 0 12px rgba(245, 158, 11, 0.8)";

    if (report.report_status === "resolved") {
      color = "#34d399";
      border = "2px solid #ffffff";
      shadow = "0 0 14px rgba(52, 211, 153, 0.85)";
    } else if (report.verification_status === "verified") {
      color = "#22d3ee";
      border = "2px solid #ffffff";
      shadow = "0 0 14px rgba(34, 211, 238, 0.9)";
    }

    return L.divIcon({
      className: "iw-custom-marker",
      html: `<div style="width:18px;height:18px;border-radius:50%;background:${color};border:${border};box-shadow:${shadow};"></div>`,
      iconSize: [18, 18],
      iconAnchor: [9, 9],
      popupAnchor: [0, -12],
    });
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function initMap(onCoordinatePicked) {
    const mapEl = document.getElementById("kyrgyzstan-map");
    if (!mapEl || typeof L === "undefined") return;

    map = L.map("kyrgyzstan-map", {
      center: KG_CENTER,
      zoom: KG_ZOOM,
      minZoom: 6,
      maxZoom: 18,
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18,
    }).addTo(map);

    markersLayer = L.layerGroup().addTo(map);
    mapEl.classList.add("map-dark-tiles");

    map.on("click", (e) => {
      if (!pickMode) return;
      const lat = Number(e.latlng.lat.toFixed(6));
      const lng = Number(e.latlng.lng.toFixed(6));
      setPickPin(lat, lng);
      if (typeof onCoordinatePicked === "function") {
        onCoordinatePicked(lat, lng);
      }
      setPickMode(false);
    });
  }

  function setPickPin(lat, lng) {
    if (!map) return;
    if (pickMarker) {
      map.removeLayer(pickMarker);
    }
    pickMarker = L.circleMarker([lat, lng], {
      radius: 9,
      color: "#c084fc",
      fillColor: "#8b5cf6",
      fillOpacity: 0.75,
      weight: 3,
    }).addTo(map);
  }

  function setPickMode(active) {
    pickMode = active;
    const banner = document.getElementById("map-pick-banner");
    const mapEl = document.getElementById("kyrgyzstan-map");
    if (banner) banner.classList.toggle("hidden", !active);
    if (mapEl) mapEl.style.cursor = active ? "crosshair" : "";
  }

  function toggleDarkTiles() {
    const mapEl = document.getElementById("kyrgyzstan-map");
    if (!mapEl) return;
    darkTiles = !darkTiles;
    mapEl.classList.toggle("map-dark-tiles", darkTiles);
  }

  function focusRegion(region) {
    if (!map) return;
    if (!region) {
      map.flyTo(KG_CENTER, KG_ZOOM, { duration: 0.7 });
      return;
    }
    map.flyTo([region.lat, region.lng], region.zoom || 10, { duration: 0.7 });
  }

  function focusReport(report) {
    if (!map) return;
    map.flyTo([report.latitude, report.longitude], 15, { duration: 0.7 });
  }

  function renderMarkers(reports, helpers) {
    if (!markersLayer) return;
    markersLayer.clearLayers();

    reports.forEach((r) => {
      const marker = L.marker([r.latitude, r.longitude], {
        icon: makePinIcon(r),
      });

      const verLabel =
        r.verification_status === "verified" ? helpers.t("verVerified") : helpers.t("verUnverified");
      const verClass = r.verification_status === "verified" ? "badge-verified" : "badge-unverified";
      const statusLabel = helpers.statusLabel(r.report_status);
      const regionName = helpers.regionLabel(r.region_id);
      const catName = helpers.categoryLabel(r.category);
      const barrierName = helpers.barrierLabel(r.barrier_type);

      const photoHtml = r.image_url
        ? `<img src="${escapeHtml(r.image_url)}" alt="${escapeHtml(r.place_name)}" style="width:100%;max-height:130px;object-fit:cover;border-radius:8px;margin:8px 0;" />`
        : "";

      const popupHtml = `
        <div style="min-width:230px;max-width:280px;font-family:inherit;">
          <div style="font-size:11px;color:#7c8fb8;margin-bottom:4px;">${escapeHtml(r.reference_code)} • ${escapeHtml(regionName)}</div>
          <div style="font-weight:800;font-size:14px;margin-bottom:6px;">${escapeHtml(r.place_name)}</div>
          <div style="display:flex;gap:5px;flex-wrap:wrap;margin-bottom:6px;">
            <span class="badge ${verClass}">${escapeHtml(verLabel)}</span>
            <span class="badge badge-open">${escapeHtml(statusLabel)}</span>
          </div>
          <div style="font-size:12px;color:#38bdf8;margin-bottom:4px;">${escapeHtml(catName)} • ${escapeHtml(barrierName)}</div>
          ${r.address_hint ? `<div style="font-size:12px;color:#a8b7d9;margin-bottom:4px;">${escapeHtml(r.address_hint)}</div>` : ""}
          <p style="font-size:12.5px;color:#dbeafe;margin:6px 0 8px;">${escapeHtml(r.description)}</p>
          ${photoHtml}
          <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;">
            <button type="button" class="btn btn-sm btn-ghost" onclick="window.IWApp.askAiForReport(${r.id})">${escapeHtml(helpers.t("btnAskAiAbout"))}</button>
            <button type="button" class="btn btn-sm btn-danger" onclick="window.IWApp.openFlagModal(${r.id})">${escapeHtml(helpers.t("btnFlagIncorrect"))}</button>
          </div>
        </div>
      `;

      marker.bindPopup(popupHtml);
      marker.addTo(markersLayer);
    });
  }

  window.IWMap = {
    initMap,
    renderMarkers,
    focusRegion,
    focusReport,
    setPickMode,
    setPickPin,
    toggleDarkTiles,
  };
})();
