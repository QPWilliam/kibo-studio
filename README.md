# KIBO Studio — Estación de Producción Local con IA (M5 Pro 48 GB)

Tu kit completo para aprovechar tu **MacBook Pro M5 Pro (48 GB)** generando servicios de alto valor en **Español, Inglés y Japonés**:

- **`web/`**: Tu vitrina comercial multilingüe (ES / EN / JP) con 2 demos interactivas en vivo (Menú QR de restaurante + Demo de localización de video 4K) lista para publicar gratis en internet.
- **`ai-studio/`**: Tus herramientas de producción 100% locales en Apple Silicon (sin pagar suscripciones ni APIs por cada generación).

---

## 1. Ver tu Vitrina Web en local (y publicarla gratis)

### Probar en tu Mac ahora mismo
```bash
cd web
python3 -m http.server 8080
```
Luego abre: `http://localhost:8080`

### Publicar gratis en internet (en 1 minuto)
- **Vercel:** `npx vercel --prod` dentro de la carpeta `web/`
- **Netlify Drop:** Arrastra la carpeta `web/` a https://app.netlify.com/drop

---

## 2. Usar tus Herramientas de IA Local (`ai-studio/`)

Todas las herramientas usan tu Apple Silicon M5 Pro y tu modelo local **`qwen3.6:latest`** en Ollama.

### A) Localizador de Video y Subtítulos 4K (`video_localize.py`)
Sueltas cualquier video o audio → tu Mac lo transcribe en segundos con `mlx-whisper`, lo traduce a **ES / EN / JP** usando `qwen3.6:latest`, guarda los archivos `.srt` y (opcionalmente) quema los subtítulos en video usando aceleración por hardware (`VideoToolbox`).

```bash
cd ai-studio
uv run video_localize.py /ruta/a/tu_video.mp4 --langs es en ja --burn es
```

### B) Generador de Fotos Comerciales FLUX (`generate_image.py`)
Crea fotos estilo estudio para menús de restaurantes, productos o banners web localmente en Apple Silicon MLX (8-bit, aprovechando tus 48 GB).

Presets disponibles: `food`, `product`, `hero`, `social`, `raw`.

```bash
cd ai-studio
# Rápido (4 pasos, FLUX.1-schnell)
uv run generate_image.py "tonkotsu ramen bowl with chashu pork and soft egg" --preset food

# Máxima calidad comercial (20 pasos, FLUX.1-dev)
uv run generate_image.py "minimalist Tokyo specialty matcha cafe interior" --preset hero --model dev
```
*(La primera vez descargará el modelo de Hugging Face automáticamente).*

### C) Generador de Mensajes de Venta en 3 Idiomas (`pitch_generator.py`)
Crea mensajes personalizados listos para copiar y pegar en Instagram, WhatsApp, LINE o correo en **Español, Inglés y Japonés educado (Keigo)**.

```bash
cd ai-studio
python3 pitch_generator.py \
  --business "Ramen Ichiban" \
  --type "restaurante de ramen en Shibuya con menú solo en japonés" \
  --channel "Instagram DM" \
  --demo-url "https://tu-link-publicado.vercel.app/#demo-menu"
```

### D) Foto de Menú en Papel → Menú QR Web en 3 Idiomas (`menu_from_photo.py`)
Tómale foto al menú en papel de cualquier restaurante (incluso en japonés) y tu Mac usa visión local (`gemma3:27b`) para generar una página web de Menú QR lista en ES / EN / JP.

```bash
cd ai-studio
python3 menu_from_photo.py /ruta/foto_menu.jpg --restaurant "Ramen Ichiban"
```

### E) Creador de Reels / TikToks / Shorts Verticales 9:16 (`reel_maker.py`)
Convierte fotos (de clientes o generadas con `generate_image.py`) en un video vertical `1080x1920` con movimiento Ken Burns y texto gancho, acelerado por Apple VideoToolbox.

```bash
cd ai-studio
python3 reel_maker.py foto1.png foto2.png foto3.png --hook "El mejor ramen de Shibuya" --out output/ramen_reel.mp4
```

---

## 3. Cómo conseguir tus primeros clientes esta semana
1. Publica la carpeta `web/` gratis (Netlify Drop o Vercel) para tener tu link real.
2. Busca en Google Maps o Instagram 10 restaurantes/cafés/barberías (primero hispanos en Japón o zonas turísticas).
3. Corre `pitch_generator.py` para cada negocio y envíales tu link con la propuesta de muestra gratuita en 48 horas.
4. Cuando un cliente diga que sí, usa `generate_image.py` para mejorar sus visuales, `video_localize.py` para sus Reels en 3 idiomas y entrega su web/menú.
