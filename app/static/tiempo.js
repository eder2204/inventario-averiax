// Muestra el tiempo en Madrid consultando /api/tiempo (que a su vez llama a Open-Meteo).
(async () => {
  const el = document.getElementById("tiempo");
  if (!el) return;
  try {
    const r = await fetch("/api/tiempo");
    if (!r.ok) throw new Error(r.status);
    const t = await r.json();
    el.textContent = `🌤️ Madrid ahora: ${t.temperatura_c} °C, viento ${t.viento_kmh} km/h (API externa: ${t.fuente})`;
  } catch {
    el.textContent = "API externa del tiempo no disponible ahora mismo.";
  }
})();
