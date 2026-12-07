/* 3D Interactive Futuristic Globe focused on Kyrgyzstan (41.2044°N, 74.7661°E)
   Uses Three.js WebGL with an automatic 2D Canvas interactive fallback. */
(function () {
  const KG_LAT = 41.2044;
  const KG_LNG = 74.7661;

  function latLngToVec3(lat, lng, radius) {
    const phi = (90 - lat) * (Math.PI / 180);
    const theta = (lng + 180) * (Math.PI / 180);
    const x = -radius * Math.sin(phi) * Math.cos(theta);
    const z = radius * Math.sin(phi) * Math.sin(theta);
    const y = radius * Math.cos(phi);
    return { x, y, z };
  }

  function initThreeGlobe(container) {
    const THREE = window.THREE;
    if (!THREE) return false;

    const width = container.clientWidth || 440;
    const height = container.clientHeight || 390;

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch (_err) {
      return false;
    }

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height);
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
    camera.position.z = 3.25;

    const globeGroup = new THREE.Group();
    scene.add(globeGroup);

    // Orient globe initially so Kyrgyzstan faces the camera cleanly
    globeGroup.rotation.y = -((KG_LNG + 90) * Math.PI) / 180;
    globeGroup.rotation.x = (KG_LAT * 0.42 * Math.PI) / 180;

    // Ambient & futuristic directional lighting
    scene.add(new THREE.AmbientLight(0x6366f1, 1.35));
    const dirLight = new THREE.DirectionalLight(0x38bdf8, 1.8);
    dirLight.position.set(4, 3, 5);
    scene.add(dirLight);

    const rimLight = new THREE.DirectionalLight(0xa855f7, 1.2);
    rimLight.position.set(-4, -2, -3);
    scene.add(rimLight);

    // Core midnight-blue sphere
    const radius = 1.08;
    const coreGeo = new THREE.SphereGeometry(radius, 48, 48);
    const coreMat = new THREE.MeshPhongMaterial({
      color: 0x0a1538,
      emissive: 0x0b1a4a,
      specular: 0x38bdf8,
      shininess: 32,
      transparent: true,
      opacity: 0.96,
    });
    globeGroup.add(new THREE.Mesh(coreGeo, coreMat));

    // Futuristic wireframe graticule
    const wireGeo = new THREE.SphereGeometry(radius * 1.008, 24, 16);
    const wireMat = new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      wireframe: true,
      transparent: true,
      opacity: 0.14,
    });
    globeGroup.add(new THREE.Mesh(wireGeo, wireMat));

    // Glowing point cloud across Earth surface
    const dotPositions = [];
    const dotColors = [];
    const cBlue = new THREE.Color(0x38bdf8);
    const cPurple = new THREE.Color(0xa855f7);

    for (let i = 0; i < 1500; i++) {
      const u = Math.random();
      const v = Math.random();
      const lat = Math.asin(2 * v - 1) * (180 / Math.PI);
      const lng = u * 360 - 180;

      // Emphasize Eurasia / Central Asia density for visual clarity
      const inEurasia = lat > 12 && lat < 70 && lng > -10 && lng < 140;
      const inAmericas = lat > -50 && lat < 65 && lng > -130 && lng < -35;
      const inAfrica = lat > -34 && lat < 35 && lng > -18 && lng < 52;
      if (!inEurasia && !inAmericas && !inAfrica && Math.random() > 0.25) continue;

      const p = latLngToVec3(lat, lng, radius * 1.015);
      dotPositions.push(p.x, p.y, p.z);

      const mix = (lat + 90) / 180;
      const col = cBlue.clone().lerp(cPurple, mix);
      dotColors.push(col.r, col.g, col.b);
    }

    const dotGeo = new THREE.BufferGeometry();
    dotGeo.setAttribute("position", new THREE.Float32BufferAttribute(dotPositions, 3));
    dotGeo.setAttribute("color", new THREE.Float32BufferAttribute(dotColors, 3));
    const dotMat = new THREE.PointsMaterial({
      size: 0.024,
      vertexColors: true,
      transparent: true,
      opacity: 0.85,
    });
    globeGroup.add(new THREE.Points(dotGeo, dotMat));

    // Atmospheric outer glow shell
    const haloGeo = new THREE.SphereGeometry(radius * 1.12, 36, 36);
    const haloMat = new THREE.MeshBasicMaterial({
      color: 0x3b82f6,
      transparent: true,
      opacity: 0.09,
      side: THREE.BackSide,
    });
    globeGroup.add(new THREE.Mesh(haloGeo, haloMat));

    // Kyrgyzstan beacon pin + animated pulse ring
    const kgPos = latLngToVec3(KG_LAT, KG_LNG, radius * 1.028);
    const pinGeo = new THREE.SphereGeometry(0.042, 20, 20);
    const pinMat = new THREE.MeshBasicMaterial({ color: 0x22d3ee });
    const kgPin = new THREE.Mesh(pinGeo, pinMat);
    kgPin.position.set(kgPos.x, kgPos.y, kgPos.z);
    globeGroup.add(kgPin);

    const ringGeo = new THREE.RingGeometry(0.055, 0.082, 32);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0xc084fc,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.9,
    });
    const pulseRing = new THREE.Mesh(ringGeo, ringMat);
    pulseRing.position.set(kgPos.x * 1.01, kgPos.y * 1.01, kgPos.z * 1.01);
    pulseRing.lookAt(kgPos.x * 2, kgPos.y * 2, kgPos.z * 2);
    globeGroup.add(pulseRing);

    // Subtle international expansion arcs radiating from Kyrgyzstan
    const expansionTargets = [
      [51.16, 71.45], // Astana
      [41.31, 69.28], // Tashkent
      [39.9, 116.4],  // Beijing
      [52.52, 13.4],  // Berlin
      [35.68, 139.69], // Tokyo
    ];

    expansionTargets.forEach(([tLat, tLng]) => {
      const start = new THREE.Vector3(kgPos.x, kgPos.y, kgPos.z);
      const endP = latLngToVec3(tLat, tLng, radius * 1.02);
      const end = new THREE.Vector3(endP.x, endP.y, endP.z);
      const mid = start.clone().add(end).multiplyScalar(0.5).normalize().multiplyScalar(radius * 1.28);
      const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
      const pts = curve.getPoints(32);
      const arcGeo = new THREE.BufferGeometry().setFromPoints(pts);
      const arcMat = new THREE.LineBasicMaterial({
        color: 0x8b5cf6,
        transparent: true,
        opacity: 0.42,
      });
      globeGroup.add(new THREE.Line(arcGeo, arcMat));
    });

    // Subtle orbital ring
    const orbitGeo = new THREE.TorusGeometry(radius * 1.28, 0.004, 12, 100);
    const orbitMat = new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.25,
    });
    const orbit = new THREE.Mesh(orbitGeo, orbitMat);
    orbit.rotation.x = Math.PI * 0.42;
    orbit.rotation.y = Math.PI * 0.14;
    scene.add(orbit);

    // Drag interaction
    let isDragging = false;
    let prevX = 0;
    let prevY = 0;
    let velX = 0;
    let velY = 0;

    const onDown = (e) => {
      isDragging = true;
      prevX = e.clientX ?? e.touches?.[0]?.clientX ?? 0;
      prevY = e.clientY ?? e.touches?.[0]?.clientY ?? 0;
    };
    const onMove = (e) => {
      if (!isDragging) return;
      const cx = e.clientX ?? e.touches?.[0]?.clientX ?? prevX;
      const cy = e.clientY ?? e.touches?.[0]?.clientY ?? prevY;
      velY = (cx - prevX) * 0.0065;
      velX = (cy - prevY) * 0.0055;
      globeGroup.rotation.y += velY;
      globeGroup.rotation.x = Math.max(-1.1, Math.min(1.1, globeGroup.rotation.x + velX));
      prevX = cx;
      prevY = cy;
    };
    const onUp = () => {
      isDragging = false;
    };

    const el = renderer.domElement;
    el.addEventListener("pointerdown", onDown);
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);

    let tick = 0;
    function animate() {
      requestAnimationFrame(animate);
      const reduced = document.body.classList.contains("reduce-motion");
      if (!isDragging) {
        if (!reduced) {
          globeGroup.rotation.y += 0.0022 + velY;
          globeGroup.rotation.x = Math.max(-1.1, Math.min(1.1, globeGroup.rotation.x + velX));
        }
        velX *= 0.92;
        velY *= 0.92;
      }
      if (!reduced) {
        tick += 0.04;
        const scale = 1 + Math.sin(tick) * 0.35;
        pulseRing.scale.set(scale, scale, 1);
        pulseRing.material.opacity = 0.55 + Math.cos(tick) * 0.35;
        orbit.rotation.z += 0.0018;
      }
      renderer.render(scene, camera);
    }
    animate();

    window.addEventListener("resize", () => {
      const w = container.clientWidth || 440;
      const h = container.clientHeight || 390;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    });

    return true;
  }

  function initFallbackCanvasGlobe(container) {
    const canvas = document.createElement("canvas");
    container.innerHTML = "";
    container.appendChild(canvas);
    const ctx = canvas.getContext("2d");

    let angle = 0;
    function draw() {
      const w = (canvas.width = container.clientWidth || 440);
      const h = (canvas.height = container.clientHeight || 390);
      const cx = w / 2;
      const cy = h / 2;
      const r = Math.min(w, h) * 0.37;

      ctx.clearRect(0, 0, w, h);

      const grad = ctx.createRadialGradient(cx - r * 0.25, cy - r * 0.25, r * 0.1, cx, cy, r * 1.15);
      grad.addColorStop(0, "rgba(56, 189, 248, 0.36)");
      grad.addColorStop(0.55, "rgba(30, 58, 138, 0.72)");
      grad.addColorStop(1, "rgba(9, 17, 40, 0.95)");

      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fillStyle = grad;
      ctx.fill();
      ctx.strokeStyle = "rgba(139, 92, 246, 0.65)";
      ctx.lineWidth = 2;
      ctx.stroke();

      // Latitude & longitude lines
      ctx.strokeStyle = "rgba(56, 189, 248, 0.22)";
      ctx.lineWidth = 1;
      for (let i = -3; i <= 3; i++) {
        const y = cy + (i / 4) * r;
        const rx = Math.sqrt(Math.max(0, r * r - (y - cy) ** 2));
        ctx.beginPath();
        ctx.ellipse(cx, y, rx, rx * 0.22, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      for (let i = 0; i < 6; i++) {
        const rx = Math.abs(Math.cos(angle + (i * Math.PI) / 6)) * r;
        ctx.beginPath();
        ctx.ellipse(cx, cy, rx, r, 0, 0, Math.PI * 2);
        ctx.stroke();
      }

      // Glowing Kyrgyzstan marker
      const kx = cx + Math.sin(angle) * r * 0.26;
      const ky = cy - r * 0.32;
      ctx.beginPath();
      ctx.arc(kx, ky, 7, 0, Math.PI * 2);
      ctx.fillStyle = "#22d3ee";
      ctx.fill();
      ctx.beginPath();
      ctx.arc(kx, ky, 14 + Math.sin(angle * 4) * 4, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(192, 132, 252, 0.85)";
      ctx.lineWidth = 2;
      ctx.stroke();

      if (!document.body.classList.contains("reduce-motion")) {
        angle += 0.008;
      }
      requestAnimationFrame(draw);
    }
    draw();
  }

  window.initInvisibleWorldGlobe = function () {
    const container = document.getElementById("globe-canvas-wrap");
    if (!container) return;
    const ok = initThreeGlobe(container);
    if (!ok) {
      initFallbackCanvasGlobe(container);
    }
  };
})();
