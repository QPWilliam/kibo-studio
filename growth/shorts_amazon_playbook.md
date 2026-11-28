# Plan de Canal: YouTube Shorts / Instagram Reels / TikTok + Amazon Afiliados

Estrategia diseñada para explotar tu **MacBook Pro M5 Pro (48 GB)** + tus **3 idiomas (ES / EN / JP)** con **$0 de inversión en inventario**.

---

## 1. El Nicho Ganador: "Curiosidades, Gadgets y Comida de Japón"
**Por qué funciona tan bien:**
- **Alto interés global:** Millones de personas en Latinoamérica, España y EE. UU. consumen contenido sobre Japón todos los días.
- **Doble monetización desde el día 1:**
  1. **YouTube Shorts / TikTok / Reels** (vistas → monetización del canal + tráfico).
  2. **Amazon Associates (Afiliados):** Cada video sobre un producto japonés viral (cuchillos japoneses, matcha ceremonial, termo Zojirushi, lámparas/gadgets minimalistas de Tokio, skincare japonés) lleva un enlace de afiliado en el comentario fijado / bio. Ganas comisión por cada compra (incluso si el usuario compra otras cosas en Amazon en las siguientes 24h).
- **Ventaja injusta:** Puedes producir el mismo Short en **Español** y en **Inglés** (2 canales paralelos) usando `video_localize.py`, `generate_image.py` y `reel_maker.py` en minutos desde tu Mac.

---

## 2. Cómo registrarte en Amazon Afiliados (Gratis)
1. **Para audiencia en español (EE. UU. / LATAM):** [Amazon Associates US](https://affiliate-program.amazon.com/) o [Amazon México](https://afiliados.amazon.com.mx/) / [Amazon España](https://afiliados.amazon.es/).
2. **Para audiencia en Japón:** [Amazon Associates Japan](https://affiliate.amazon.co.jp/).
3. Empieza creando tu canal de YouTube + cuenta de Instagram/TikTok, sube tus primeros 5–10 Shorts constantes y luego envía tu solicitud con el enlace del canal.

---

## 3. Tus Primeros 5 Guiones Listos para Producir en tu Mac (30–40 segundos)

### Short #1 — Matcha Ceremonial Japonés (Alto CTR en Amazon)
- **Hook (0–3s):** *"Por qué el matcha en Tokio sabe 10 veces mejor que el de cualquier cafetería..."*
- **Desarrollo (3–25s):** Explica los 2 secretos: 1) color verde vibrante de primera cosecha (Uji/Kyoto) vs. matcha oxidado amarillento, y 2) batidor de bambú (*chasen*) con agua a 80°C (nunca hirviendo).
- **CTA + Afiliado (25–35s):** *"Te dejé en el comentario fijado el matcha japonés auténtico y el kit de bambú que sí vale la pena en Amazon."*
- **Prompt para `generate_image.py`:** `"ceremonial uji matcha being whisked with bamboo chasen in black ceramic chawan bowl, Tokyo minimalist cafe"`

### Short #2 — El Termo Japonés que Mantiene el Hielo 24 Horas (Zojirushi)
- **Hook (0–3s):** *"En Japón nadie compra termos gigantes de moda — todos usan este."*
- **Desarrollo (3–25s):** Muestra por qué el termo japonés ultra ligero de acero inoxidable con cierre de un clic cabe en cualquier bolsillo, no gotea jamás y mantiene café hirviendo o agua helada todo el día.
- **CTA + Afiliado (25–35s):** *"Si quieres probar el modelo original japonés, dejé el link directo en mi bio / comentario fijado."*
- **Prompt para `generate_image.py`:** `"sleek matte black Japanese stainless steel insulated travel mug on wooden desk in Tokyo morning light"`

### Short #3 — 3 Cosas que NO Sabías de los Restaurantes de Ramen en Tokio
- **Hook (0–3s):** *"Si vas a Japón y haces esto en un restaurante de ramen, te van a mirar raro..."*
- **Desarrollo (3–25s):** 1) Comprar el ticket en la máquina antes de sentarte, 2) Sorber fuerte los fideos es señal de respeto al chef, 3) No se deja propina en Japón.
- **CTA (25–35s):** *"Guarda este video para tu viaje a Japón y sígueme para más secretos reales desde Tokio."*
- *(Este video trae seguidores masivos y virales que luego ven tus videos con enlaces de Amazon).*

### Short #4 — El Cuchillo Japonés que Dura Toda la Vida (Santoku)
- **Hook (0–3s):** *"Un solo cuchillo japonés reemplaza el 90% de los cuchillos de tu cocina."*
- **Desarrollo (3–25s):** Qué significa *Santoku* ("tres virtudes": carne, pescado y verduras), por qué el acero japonés mantiene el filo mucho más tiempo y el truco para afilarlo con piedra de agua.
- **CTA + Afiliado (25–35s):** *"Te dejé mi recomendación calidad-precio de cuchillo Santoku japonés en el enlace fijado."*
- **Prompt para `generate_image.py`:** `"artisan Japanese Damascus Santoku chef knife on hinoki cypress cutting board with fresh green scallions, dramatic studio lighting"`

### Short #5 — Skincare Japonés Minimalista (Efecto Piel de Vidrio)
- **Hook (0–3s):** *"Por qué las rutinas de skincare en Japón solo tienen 3 pasos y cuestan la mitad..."*
- **Desarrollo (3–25s):** Limpieza en aceite suave, loción hidratante con ácido hialurónico y protector solar japonés ultraligero que no deja la cara blanca ni grasosa.
- **CTA + Afiliado (25–35s):** *"Los 3 productos japoneses exactos los dejé enlazados en el comentario fijado."*

---

## 4. Flujo de Producción Diario en tu M5 Pro (15 minutos por Short)
1. **Genera 3 imágenes verticales rápidas (`--quantize 4`):**
   ```bash
   cd ai-studio
   uv run generate_image.py "tu prompt en inglés" --preset social --quantize 4 --width 768 --height 1024 --out output/images/short1_01.png
   ```
2. **Graba tu voz (30s con tu celular o micrófono de la Mac)** leyendo el guion en español (y opcionalmente en inglés).
3. **Ensambla el Reel vertical `1080x1920` en 2 segundos:**
   ```bash
   uv run reel_maker.py output/images/short1_01.png output/images/short1_02.png output/images/short1_03.png \
     --hook "Por qué el matcha en Tokio sabe 10x mejor" \
     --audio mi_voz.m4a \
     --out output/short1_es.mp4
   ```
4. **Subtitula automáticamente en ES / EN / JP con tu GPU:**
   ```bash
   uv run video_localize.py output/short1_es.mp4 --langs es en ja --burn es
   ```
5. **Sube el mismo video** a **YouTube Shorts + Instagram Reels + TikTok** todos los días durante 30 días.
