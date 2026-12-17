---
name: blocky-3d-story-video
description: Crea videos cortos narrados con personajes de bloques (estilo Roblox) en un mundo 3D hecho por código (Three.js + Remotion, sin generadores de imagen o video). El usuario solo elige el título y entrega su voz; lo demás lo hace y lo revisa la skill hasta entregar el video. Úsala solo cuando el usuario pida un video, historia, guion, personajes o storyboard de BLOQUES o estilo Roblox, o cuando esté trabajando dentro de un estudio creado por esta skill.
---

# Video de historias con personajes de bloques

Produce un video vertical corto, narrado, con personajes de bloques de caras planas, un pueblo 3D con textura y neblina, subtítulos de 2 o 3 palabras con la palabra hablada en amarillo, formato 9:16, un plano nuevo casi en cada frase y una historia con la forma medida en 10 guiones de muestra. Un motor por código dibuja todo: tú escribes **archivos de datos**, no código.

Crea historias, personajes y mundos **originales**. Nunca copies la historia, los personajes ni los diseños del video de referencia ni de las muestras.

## Idioma (obligatorio)
- Habla con el usuario en **español latino** y escribe en español los títulos, guiones, subtítulos y explicaciones.
- Las guías de `references/` están en inglés: úsalas como instrucciones y como patrón de forma. No traduzcas sus frases palabra por palabra.
- Equivalencias de estructura: "In this world," es **"En este mundo,"**; "You see," es **"Verás,"**; el remate "Now ..." es **"Y ahora ..."**.
- En español se habla a unas **165 palabras por minuto**: una historia de 2 minutos tiene **330 a 390 palabras** (la comedia de viaje en el tiempo, 200 a 230).

## Si llegó como archivo adjunto
Si el usuario te pasó esta skill en un ZIP y dice que la uses, copia la carpeta completa `blocky-3d-story-video` a tu carpeta de skills (en Antigravity para Windows: `%USERPROFILE%\.gemini\config\skills\`), avísale y continúa. No cambies ni borres otras skills.

## Cualquier tema
La skill sirve para **cualquier tema**: cuento, colegio, deporte, ciencia, historia, terror, mascotas, mar, nieve, espacio, ciudad. Nunca cambies el tema del usuario para que encaje en los escenarios antiguos (pueblo, patio, cocina).
- **Si el usuario trae su tema**, los 10 títulos giran sobre ese tema. **Si trae su guion**, úsalo tal cual: solo señala las frases que no se puedan mostrar. Las formas medidas de las muestras son una ayuda, no una obligación, y las líneas `CHECK` de estructura no aplican a un guion propio.
- **Lugares:** usa el escenario libre `stage` (suelo, habitación y decorado a elección) para todo lo que no sea un pueblo. Pon `setParams.place` con el nombre del lugar.
- **Acciones:** todo lo que se mueve (llega un auto, cae una caja, camina un perro, sube el agua, se abre una puerta) se hace con `mover` o `doubleGate`.
- **Ambiente:** `particles` (nieve, burbujas, hojas, confeti, polvo, estrellas), los efectos de siempre y los looks `DAY_BLUE`, `SNOW_DAY`, `UNDERWATER`, `NIGHT_COOL`, `SPACE`, `HORROR_GREEN`.
- **Letreros:** `sign`, con texto corto.
- Si algo no sale con datos, amplía el motor (`references/extending.md`), dibuja un cuadro y míralo antes de seguir. Avisa al usuario en una línea.

## Antes de empezar en una computadora nueva
1. Comprueba `node -v` (18 o más) y `python --version` (3.10 o más; si `python` abre la tienda de Windows, usa `py -3`).
2. Si falta alguno, pregunta una sola vez y lo instalas: `winget install OpenJS.NodeJS.LTS` y `winget install Python.Python.3.12`. Después cierra y abre la terminal.
3. Comprueba que haya unos **6 GB libres** en el disco. Las librerías, el navegador sin pantalla y el modelo de voz ocupan varios GB.
4. Avisa que el video se dibuja en su propia computadora: sin tarjeta de video, unos 15 minutos para un video de 2 minutos y medio. Si falla por memoria, usa `--concurrency=1`.

## Cuidar el cupo de la cuenta
En la cuenta gratis el cupo es limitado y semanal. Por eso:
- Después de cada etapa guarda `projects/<nombre>/estado.md`: etapa terminada, archivos hechos y lo que sigue. Si el usuario escribe **continúa**, léelo y sigue desde ahí; no rehagas nada.
- No releas guías que ya leíste en la conversación y no uses subagentes.
- Al corregir, dibuja solo los cuadros que cambiaron.

## El estudio
Una carpeta de trabajo guarda el motor, el proyecto de cada video y las lecciones. Búscala antes que nada:
- Si el usuario ya tiene un estudio (carpeta con `lab/lessons.md` y `projects/`), úsalo. **Nunca copies la plantilla encima de un estudio existente.**
- Si el estudio es de una versión anterior de esta skill, copia desde `template/scripts/` solo `mix_audio.py` y `revisar.py`.
- Si no, créalo: copia `template/` a la carpeta que diga el usuario (por defecto `blocky-studio`) y haz la instalación de `references/troubleshooting.md` ("First-time setup"). Avisa antes que descarga librerías, un navegador sin pantalla y un modelo de voz (unos 2 GB).

Requisitos: Node.js 18 o más, Python 3.10 o más. En Windows usa siempre `.venv/Scripts/python`. **No escribas archivos JSON con `Set-Content -Encoding UTF8` de PowerShell 5.1**: agrega una marca invisible (BOM) que rompe `npm`.

Al empezar cada sesión en el estudio, lee `lab/lessons.md`. Manda sobre los valores por defecto de esta skill.

## El proceso
Nueve etapas. **Solo te detienes dos veces (✋): al elegir el título y al pedir la voz.** Desde que llega la voz haces las etapas 4 a 9 de corrido, sin pedir aprobación, y entregas el video terminado. Quien usa esta skill quiere ver el resultado, no revisar tu trabajo. Si el usuario pide ver las etapas una por una, hazlo.

| # | Etapa | Entregas | Aprobación |
|---|---|---|---|
| 1 | Títulos | 10 títulos con su premisa | ✋ elige uno |
| 2 | Guion | el guion, revisado contra las muestras | junto con la voz |
| 3 | Voz | guion final y grabación del usuario | ✋ la entrega |
| 4 | Personajes | reparto y hojas de personajes | — |
| 5 | Planos y storyboard | storyboard revisado | — |
| 6 | Proyecto | sonidos y mezcla | — |
| 7 | Render | el MP4 | — |
| 8 | Revisión de calidad | puntaje e informe | — |
| 9 | Aprender | lecciones para el siguiente video | — |

### 1. Títulos ✋
Lee `references/title-script-style.md` y `references/titles-and-scripts.md`. Ofrece 10 títulos numerados con las formas medidas, cada uno con su mundo en una línea, el rasgo del narrador y los escenarios que usaría. Ninguno puede repetir el mundo, el poder o los nombres de una muestra. Espera la elección.

### 2. Guion
Crea el proyecto copiando `projects/example/`. Planea las 12 partes de la historia y cada detalle sembrado con su pago, y escribe el guion en `projects/<nombre>/script.txt`. Ejecuta:
```
.venv/Scripts/python scripts/script_check.py projects/<nombre>/script.txt
```
Corrige cada línea `CHECK`. Las líneas de estructura son guías pensadas para muestras en inglés: si una frase en español suena mejor y la historia cumple la función, explícalo al usuario en vez de forzarla. Antes de mostrarlo, comprueba que la historia **se pueda ver**:
- Cada frase con una acción (tirar, rajarse, apagarse, entregar algo) debe poder mostrarse con `references/catalogue.md`. Si el motor no puede, cambia la frase **ahora**: después de grabar la voz ya no se cambia.
- La historia pasa por **al menos 4 lugares** (3 si dura menos de minuto y medio) y ninguno ocupa más de la mitad. Ningún tramo de más de unos 25 palabras ocurre en el mismo sitio.
- El clímax tiene algo que se mueve a la vista (una barra que se desliza, una puerta que se abre).

Muestra el guion y una línea sobre qué hace nueva la historia, y pide la voz en el mismo mensaje. Junto al pedido entrega una descripción de voz lista para copiar (tono según la historia, ritmo ágil, pausas muy cortas) para ElevenLabs, Gemini TTS o la herramienta que el usuario use, y dile que también puede grabarla con su propia voz.

### 3. Voz ✋
Pide al usuario la grabación del guion aprobado (su voz o una de texto a voz, por ejemplo Gemini TTS en Google AI Studio). Guárdala como `projects/<nombre>/audio/narration.wav` y ejecuta:
```
.venv/Scripts/python scripts/align.py projects/<nombre>/audio/narration.wav projects/<nombre>/script.txt projects/<nombre>/words.json
.venv/Scripts/python scripts/voice_check.py projects/<nombre>/audio/narration.wav projects/<nombre>/words.json
```
Si la grabación sirve, sigue de corrido y deja el ritmo y las pausas para el informe final. Detente solo si no se puede usar (palabras que no se entienden, ruido fuerte, falta parte del guion). **Nunca cambies su voz: ni volumen, ni velocidad, ni una voz sintética sin que lo pida.**

- **Pausas muy largas** (mediana muy por encima de 0.36 s): ofrece acortarlas con `scripts/tighten_pauses.py <entrada.wav> words.json <salida.wav>` (solo quita silencio), conserva el original y deja que escuche el nuevo antes de aprobar.
- Si pide una descripción de voz, lee `references/voice.md`. No generes la voz tú sin que lo pida.

### 4. Personajes
Relee el guion aprobado y lista cada personaje y multitud. Escribe `projects/<nombre>/cast.json` (opciones en `references/catalogue.md`) y renderiza las hojas:
```
npx tsx scripts/sheet-props.ts projects/<nombre> sheet.cast
npx remotion still src/index.ts CastSheet out/<nombre>_cast.png --props=projects/<nombre>/sheet.json --gl=angle
npx tsx scripts/sheet-props.ts projects/<nombre> sheet.faces
npx remotion still src/index.ts FaceSheet out/<nombre>_faces.png --props=projects/<nombre>/sheet.json --gl=angle
```
La hoja muestra unos cinco personajes por fila; con más, haz dos hojas. Compáralas con la lista de `references/qa-and-learning.md` (sección 1) y corrige antes de seguir. Di lo que el guion necesita y el motor no tiene: cosas pequeñas son datos (`references/catalogue.md`); lo grande es trabajo de motor (`references/extending.md`) y se avisa antes del storyboard.

### 5. Planos y storyboard
Reglas para todos los planos:
- **Primero los lugares:** genera `story.json`, corre `build-video.ts`, `storyboard.ts` y `revisar.py projects/<nombre>` (sin carpeta de cuadros) y corrige lugares y cámara **antes** de dibujar.
- **Puertas, cerrojos, vehículos y objetos que se mueven:** usa `doubleGate` o `mover`. No los simules con cajas quietas: un cerrojo hecho así sale como un cuadro negro.
- **Personajes de distinta estatura:** `scale` en `cast.json` (0.72 niño, 1.2 gigante).
- **Lo que un personaje sostiene** va pegado a su brazo o lo sigue con `follow`; nada flotando.
- **Luz según el momento:** no todo el video con el mismo look; en tormenta o noche los personajes también se oscurecen.
- **Caras vivas:** la boca sigue las palabras (`talk`), todos parpadean, la expresión cambia en la palabra que la motiva, los ojos miran cosas (`look`) y las multitudes tienen un `mood`.
- **Movimiento real:** quien camina o corre avanza de verdad (`to` / `path`), lo suyo viaja con él (`follow`) y la cámara acompaña.
- **Sin escenas de perfil con muebles entre personajes.** Usa plano por sobre el hombro, primer plano y plano de dos de frente con la mesa abajo.

El storyboard muestra un cuadro por plano. En los planos con desplazamiento o cámara que sigue, renderiza además cuadros al 15 % y al 85 % y revisa ambos.

Escribe `projects/<nombre>/story.json` (`references/story-format.md`) y ejecuta:
```
npx tsx scripts/build-video.ts projects/<nombre>
npx tsx scripts/storyboard.ts projects/<nombre>
npx remotion render src/index.ts Final out/<nombre>_board --props=projects/<nombre>/storyboard.json --sequence --image-format=jpeg --gl=angle --concurrency=1 --timeout=180000
.venv/Scripts/python scripts/board_sheet.py projects/<nombre> out/<nombre>_board out/<nombre>_storyboard.jpg
.venv/Scripts/python scripts/qa_score.py frames out/<nombre>_board lab/target/profile.json
```
Con más de unos 30 planos, genera los planos con un script pequeño (ver "Long stories" en `references/story-format.md`) y renderiza el storyboard en tandas de 17 cuadros (`references/troubleshooting.md`).

### 5b. Revisión obligatoria (antes de crear el video)
1. Automática. Corrige hasta que no quede ningún `FALLO`:
```
.venv/Scripts/python scripts/revisar.py projects/<nombre> out/<nombre>_board
```
2. Con tus ojos. **Abre las imágenes**: no confíes en lo que creas haber programado. Comprueba:
   - Todo letrero se lee completo.
   - Los objetos importantes se reconocen (un cerrojo parece un cerrojo y no un cuadro negro).
   - Cada acción que dice la voz se ve en ese momento.
   - En el clímax algo cambia entre el 15 % y el 85 % del plano.
   - El protagonista no sale cortado por el borde.
   - No hay objetos raros sin explicación ni cosas flotando que deberían estar en una mano.
   - Los primeros 3 segundos son cercanos y con algo pasando.
3. Vuelve a renderizar solo lo corregido. **Máximo 3 vueltas**; lo que no se pueda arreglar, dilo en el informe final.

### 6. Proyecto
**Primero los sonidos.** Lee `sfx/usage.md`. Usa los sonidos base (pops, clics, whooshes, subidas, transición, obturador, reloj, carga, dinero) en todo el video, y los del mundo de la historia (lluvia, fuego, trueno, multitud). Usa los que vienen incluidos. Solo si falta uno indispensable, anótalo en `projects/<nombre>/sfx_wanted.json`, pregunta una vez antes de descargar y baja grabaciones de dominio público:
```
.venv/Scripts/python scripts/sfx_fetch.py projects/<nombre>/sfx_wanted.json sfx
```
Rechaza imitaciones y sonidos equivocados (`--redo nombre`). Colócalos en la lista `sfx` de cada plano, vuelve a correr `build-video.ts` y mezcla:
```
.venv/Scripts/python scripts/mix_audio.py projects/<nombre>/audio/narration.wav projects/<nombre>/words.json public/audio/<nombre>.wav --sounds projects/<nombre>/sounds.json --sfx-dir sfx [--music musica.wav] [--music-db -33]
```
**Música:** va a **-33 dB** sobre la pista, muy de fondo, para que nunca compita con la voz. No la subas por un puntaje: solo si el usuario lo pide. La voz conserva su volumen original. Si el usuario da un archivo, pásalo con `--music` y dile que confirme que tiene derecho a usarlo; sin archivo se usa un fondo sintetizado.

Avisa en una línea que empieza el render y sigue sin esperar:
```
npx remotion render src/index.ts Final out/<nombre>.mp4 --props=projects/<nombre>/final.json --gl=angle --crf=16 --concurrency=2 --timeout=180000
```

### 7. Render
Usa rutas relativas y siempre `--gl=angle`. Al terminar entrega **el MP4 y también el WAV de la mezcla** (`public/audio/<nombre>.wav`), por si el usuario quiere montarlo aparte.

### 8. Revisión de calidad
Sigue `references/qa-and-learning.md` (sección 3): tiempos, puntaje contra el perfil, revisión visual con ojos frescos (un subagente si puedes) y `qa_score.py log`. Informa el puntaje, los anteriores, lo más flojo con sus números y los cuadros que miraste. Si el registro dice **GOAL REACHED** (85 o más), dilo primero.

### 9. Aprender
El informe final es corto: dónde está el video, cuánto tardó, qué no quedó bien y qué puede mejorar el usuario en su voz. No empieces una segunda versión sin que la pida.

Mientras `lab/config.json` tenga `"self_improve": true`: escribe `lab/reports/<nombre>.md`, actualiza `lab/lessons.md` y di qué harás distinto.

## Reglas de todas las etapas
- Los personajes quedan quietos entre gestos; la vida la pone la cámara con un acercamiento en casi todos los planos.
- Las caras cambian en la palabra que lo motiva; los gestos empiezan en una palabra.
- La base del subtítulo va al 66 % de la altura: deja las caras en el 40 % de arriba.
- Solo dos transiciones: corte seco y barrido rápido.
- Toda afirmación sobre la calidad sale de un archivo que renderizaste y miraste, o de un número impreso. Si saltaste una revisión, dilo.

## Lo que no puede hacer
- Todo está hecho de bloques: los animales y vehículos se arman con `mover` y salen sencillos. No hay manos ni dedos.
- La voz la entrega el usuario.
- El puntaje mide estilo más una revisión visual: es una pista, no una prueba.
- No usa Roblox Studio ni Blender, ni se conecta con ellos.

## Archivos de consulta
| Archivo | Cuándo |
|---|---|
| `references/title-script-style.md` | etapas 1 y 2 |
| `references/titles-and-scripts.md` | etapas 1 y 2 |
| `references/script-rules.md` | etapa 2 |
| `references/voice.md` | etapa 3 |
| `references/long-story-example.py` | etapa 5: generador completo de una historia larga (copia sus ayudas, no su historia) |
| `references/catalogue.md` | etapas 4 y 5 |
| `references/story-format.md` | etapa 5 |
| `references/qa-and-learning.md` | etapas 4, 5, 8 y 9 |
| `references/troubleshooting.md` | instalación y errores |
| `references/extending.md` | cuando falta algo en el motor |
