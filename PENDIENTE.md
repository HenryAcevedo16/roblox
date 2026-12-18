# Pendiente — `dont-lose-your-shadow` (v4)

Estado guardado el **2026-12-18** después de detener el render paralelo de la **v4** para subir los avances a GitHub.

## ✅ Ya terminado y guardado en el repo
- **Script actualizado (`v4`)**: [build_blender_movie.py](blocky-studio/projects/dont-lose-your-shadow/build_blender_movie.py)
  - Lente amplia de **24 mm** + solver automático de distancia 9:16 (**0 alertas de corte** en los 42 planos).
  - Caminata real sin efecto caminadora ni *moonwalk* (`atan2` bloqueado a la dirección de avance, pasos sincronizados por distancia recorrida y `step_back` para retroceder).
  - **0 colisiones** en todas las zonas (incluyendo fuera de cámara).
  - **Old Pete y su esposa corregidos**: carrete rojo en la mano izquierda de la esposa (`LowerArm_L`), cuerda blanca conectada por matriz 3D exacta a la cintura de Pete, lentes con montura abierta y Owen fuera de escena durante esa toma.
  - **Atlas de 12 caras animadas** por personaje (`happy`, `smile`, `talk_open`, `smirk`, `worried`, `scared`, `shocked`, `blink`, `blink_happy`, `determined`, `awe`, `sneeze`) con cambio instantáneo en 1 cuadro, parpadeos automáticos y movimiento de boca al hablar.
  - **Reacciones sincronizadas exactas con `words.json`** (`sneezes` F483, `peels` F660, `flickers` F1008, `smack` F1031 / F2777-2811, `Boom!` F1430, `Zero.` F2013, `tore` F2046, `floated` F2081, `Click.` F2636, `turned` F2689, `beam` F2849, `shook` F2881, `Crack!` F2909, `burst` F2937, `raced` F3037, `snapped` F3074, `dropped` F3139, `silent/awe` F3195-3274, `work` F3298, `cut` F3441).
  - Duración exacta ajustada a **3,468 cuadros** (`115.60 s` a `30 fps`).
- **Escena Blender lista para renderizar v4**: [dont_lose_your_shadow.blend](dont_lose_your_shadow.blend)
- **Verificación visual de caras v4**: [v4_faces_sheet.png](blocky-studio/projects/dont-lose-your-shadow/previews/v4_faces_sheet.png) (y los 9 cuadros `v4_*.png`).
- **Scripts de render y mezcla listos**:
  - [render_parallel.py](blocky-studio/projects/dont-lose-your-shadow/render_parallel.py) (4 procesos paralelos, rangos `1–867`, `868–1734`, `1735–2601`, `2602–3468`).
  - [mux_final.py](blocky-studio/projects/dont-lose-your-shadow/mux_final.py) (corregido para FFmpeg 9: `-fps_mode vfr -update 1`).
- **Último MP4 completo subido**: [dont_lose_your_shadow.mp4](dont_lose_your_shadow.mp4) *(corresponde a la **v3**; aún no incluye el atlas de 12 caras ni el timing fino de la v4)*.

---

## ⏳ Lo que está pendiente
1. **Terminar el render completo de la v4 (3,468 cuadros)**
   - El render anterior se canceló por indicación del usuario antes de terminar (los archivos parciales en `chunks/` fueron excluidos del repo por `.gitignore`).
   - Para correrlo desde cero (~25–30 min en gráfica integrada `Intel UHD Graphics 770`):
     ```powershell
     python "blocky-studio\projects\dont-lose-your-shadow\render_parallel.py"
     ```
   - Esto genera automáticamente `render_raw.mp4`, mezcla el audio + subtítulos en `dont_lose_your_shadow.mp4` y crea la hoja de verificación con subtítulos quemados en `blocky-studio\projects\dont-lose-your-shadow\previews\final_verify_v4.png`.
2. **Revisar visualmente `final_verify_v4.png` y ver el MP4 final completo**
   - Confirmar que los cambios de cara, parpadeos, sincronización con la voz y el encuadre se sientan fluidos y naturales.
3. **Subir la v4 final (MP4 + `final_verify_v4.png`) a GitHub** una vez aprobada.
4. **Opcional (mejoras futuras):**
   - Renderizar en `1080×1920` (si se usa una PC con GPU dedicada) en lugar de `720×1280`.
   - Probar si algún gesto o cambio de cara adicional necesita ajuste tras ver la v4 completa.
