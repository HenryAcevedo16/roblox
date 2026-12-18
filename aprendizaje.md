# Aprendizaje — Personajes y Animación Roblox R15 en Blender

Registro de las técnicas y parámetros validados en **Blender 5.3.0 (`BLENDER_EEVEE`)** que lograron un aspecto y movimiento fluido estilo **Roblox Shorts (Moon Animator)**, eliminando el aspecto robótico.

- **Archivo base guardado:** [roblox_r15_base.blend](file:///C:/Users/168056/Documents/roblox/roblox_r15_base.blend)
- **Video de referencia generado:** [blender_r15_test.mp4](file:///C:/Users/168056/Documents/roblox/blender_r15_test.mp4)

---

## 1. Rig articulado estilo Roblox R15 (12 huesos / 15 partes)
Para evitar el movimiento rígido de bloques de una sola pieza (R6), dividir siempre el cuerpo en articulaciones R15:

| Hueso | Padre | Cabeza (Z) | Cola (Z) | Función |
|---|---|---|---|---|
| `Root` | — | `0.00` | `0.25` | Posición general, rebote de caminata y salto |
| `LowerTorso` | `Root` | `1.00` | `1.32` | Cadera, balanceo lateral (`hip sway`) y cinturón |
| `UpperTorso` | `LowerTorso` | `1.32` | `2.00` | Pecho, contratorsión al caminar, respiración y mochila |
| `Head` | `UpperTorso` | `2.00` | `2.62` | Cabeza, inclinación y seguimiento de mirada |
| `UpperArm_L / R` | `UpperTorso` | `±0.75, 1.82` | `±0.75, 1.48` | Hombro (centro articular para evitar huecos al levantar el brazo) y brazo superior |
| `LowerArm_L / R` | `UpperArm_L / R` | `±0.75, 1.48` | `±0.75, 1.00` | **Codo**, antebrazo, puño y mano |
| `UpperLeg_L / R` | `LowerTorso` | `±0.25, 1.00` | `±0.25, 0.50` | Cadera y muslo |
| `LowerLeg_L / R` | `UpperLeg_L / R` | `±0.25, 0.50` | `±0.25, 0.00` | **Rodilla**, espinilla y zapatilla con suela |

### Geometría y detalles
- **Biseles (Bevel):** usar modificador `BEVEL` (`width: 0.032–0.04`, `segments: 3`) en torso y extremidades para que los bordes capturen luz especular.
- **Cabeza estilo Roblox:** cilindro de 36 vértices (`radius: 0.31`, `depth: 0.60`), `BEVEL` (`width: 0.10`, `segments: 5`) y `shade_smooth()`.
- **Accesorios 3D:** mochila con bolsillo y tirantes en `UpperTorso`, lentes con marco y cristal translúcido (`Alpha: 0.22`) en `Head`, audífonos en `Head`, bufanda en `UpperTorso`, cabello por capas con flequillo en `Head`.
- **Cara 512×512 (`numpy`):** proyectar UV solo en la cara frontal (`co.y < -0.08`). Ojos ovalados altos con doble brillo blanco, cejas arqueadas, rubor suave y sonrisa amplia estilo Roblox clásico.

---

## 2. Materiales e iluminación estilo Roblox
- **Conversión de color:** convertir siempre colores hex sRGB a espacio lineal con `(c / 255.0) ** 2.2` para evitar colores lavados/pastel.
- **Acabado plástico brillante (Roblox SmoothPlastic):**
  - Piel / cara: `Roughness: 0.35–0.36`, `Coat Weight: 0.25`, `Coat Roughness: 0.25`.
  - Ropa / cabello: `Roughness: 0.48–0.60`, `Coat Weight: 0.10–0.18`.
- **Gestión de color:** `scene.view_settings.view_transform = 'Standard'` y `exposure = -0.1` para colores vivos y saturados en Shorts.
- **Iluminación 3 puntos:** `SUN` cálido (`energy: 2.4`), `AREA` de relleno frío (`energy: 65`) y `AREA` trasera de contorno/rim (`energy: 90`).

---

## 3. Principios de animación fluida (sin rigidez robótica)
Hornear/interpolar curvas suaves (`smoothstep`, `sin`/`cos` con desfases cada 2 cuadros a 30 fps):
1. **Respiración sutil (`idle`):** el pecho (`UpperTorso`) y brazos oscilan suavemente (`±1.8°`) para que nadie quede congelado.
2. **Caminata R15 orgánica:**
   - **Rodillas:** `LowerLeg` se flexiona hacia atrás hasta `-48°` al pasar la pierna.
   - **Codos:** `LowerArm` se flexiona entre `14°` y `42°` en el impulso hacia adelante.
   - **Cadera y torso:** balanceo lateral de `LowerTorso` (`±5°`) + contratorsión de `UpperTorso` (`±10°`) + rebote vertical doble en `Root` (`0.09 m`).
3. **Gestos articulados (ej. saludo):** elevar `UpperArm` (`125°`) y mover el antebrazo desde el codo (`LowerArm`), acompañando con inclinación de cabeza y torso.
4. **Salto con física:**
   - **Anticipación (0.32 s):** agachado con rodillas a `-64°`, torso inclinado hacia adelante y brazos atrás.
   - **Vuelo (0.70 s):** parábola `sin(u * pi) * 0.95 m`, brazos arriba (`155°`) y rodillas recogidas.
   - **Aterrizaje amortiguado:** compresión con decaimiento exponencial (`exp(-t * 2.2)`) volviendo a la postura neutral.

---

## 4. Notas técnicas de Blender 5.3.0 (Python / MCP)
- **Idioma de nodos:** no buscar nodos por nombre (`nodes.get("Principled BSDF")`), porque cambia según el idioma de Blender. Buscar siempre por tipo: `n.type == 'BSDF_PRINCIPLED'` y `n.type == 'BACKGROUND'`.
- **Exportar MP4 en Blender 5.3:** usar `scene.render.image_settings.media_type = 'VIDEO'` (ya no existe `file_format = 'FFMPEG'`), con `ffmpeg.format = 'MPEG4'` y `ffmpeg.codec = 'H264'`.
- **Cortes secos de cámara en Blender 5.3:** `action.fcurves` cambió por el sistema de capas de animación; para cortes instantáneos, colocar keyframes en cuadros adyacentes (ej. `90` y `91`).
- **Tiempos de render EEVEE:** usar `720×1280` y `taa_render_samples = 8` para pruebas rápidas, y `1080×1920` con `16` muestras para el render final.
- **Ejes locales de huesos en Blender (CRÍTICO — evitar brazos/piernas al revés):**
  - El personaje mira hacia `-Y` (`+X` = izquierda `_L`, `-X` = derecha `_R`, `+Z` = arriba).
  - **Huesos hacia abajo** (`UpperArm`, `LowerArm`, `UpperLeg`, `LowerLeg`, donde `head.z > tail.z`): tienen eje local `+Y` apuntando hacia **abajo (`-Z`)** y `+Z` hacia **atrás (`+Y`)**. Por regla de la mano derecha:
    - **`rot_x` negativo (`-θ`)** mueve la extremidad hacia **adelante / arriba** (saludo `-125°`, salto `-154°`, flexión natural de codo `-14°` a `-42°`, muslo hacia adelante).
    - **`rot_x` positivo (`+θ`)** mueve hacia **atrás** (brazos atrás en anticipación, flexión natural de rodilla `+48°` a `+64°`).
    - **`rot_y`** es torsión axial sobre el propio brazo (NO abrir los brazos). Para abrir brazos lateralmente y agitar la mano al saludar, usar **`rot_z`** con modo **`rotation_mode = 'ZXY'`** (`+Z` abre `UpperArm_R` hacia `-X`; `-Z` abre `UpperArm_L` hacia `+X`).
  - **Huesos hacia arriba** (`Root`, `LowerTorso`, `UpperTorso`, `Head`, donde `tail.z > head.z`): tienen eje local `+Y` = **arriba (`+Z` mundo)** y `+Z` = **adelante (`-Y` mundo)**.
    - El rebote vertical y el salto de `Root` van en **`Root.location[1]`** (eje local `Y`), **no** en `location[2]`.
    - La torsión/giro (`yaw`) de torso/cabeza va en **`rotation_euler[1]`** (`Y`) y la inclinación lateral (`roll`) en **`rotation_euler[2]`** (`Z`).


---

## 5. Lecciones de "Don't Lose Your Shadow" v3 (2026-12-18)
- **Encuadre 9:16 sin cortes:** lente de 24 mm + solver automático de distancia por plano (envolvente completa de cada personaje: pies, sombrero, brazos) y verificación `world_to_camera_view` en inicio/medio/final de cada plano. Objetivo: 0 alertas.
- **Caminata sin efecto caminadora ni "moonwalk":** la orientación siempre se calcula con `atan2(dx, -dy)` según la dirección real de avance; la fase del paso se calcula por distancia recorrida (1.34 m por ciclo caminando, 2.05 m corriendo), sin `max(1.0, ciclos)`. Para retroceder usar `step_back` (mira al frente, pasos hacia atrás).
- **Paralaje:** el objetivo de cámara no sigue 100 % al personaje (se ancla ~68 % al punto medio) para que se le vea cruzar el cuadro.
- **Cero traspasos:** carriles separados, formación fija en V para grupos y detector de colisiones cuadro a cuadro (radio 0.68 × escala) contra personajes y vehículos.
- **Cuerdas/objetos que unen personajes:** calcular los extremos con la matriz evaluada del hueso (`arm.matrix_world @ pose.bones[...].tail`), nunca con offsets fijos.
- **Render rápido en EEVEE 5.3 sin GPU dedicada:** hornear biseles en la malla (bmesh), sombras solo en el sol principal, 3–4 muestras, y 4 procesos de Blender en paralelo por rangos de cuadros + `ffmpeg concat`.
- **FFmpeg 9:** `-vsync` ya no existe; usar `-fps_mode vfr` y `-update 1` para guardar una sola imagen.
