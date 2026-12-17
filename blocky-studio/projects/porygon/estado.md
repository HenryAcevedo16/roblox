# porygon — estado

- Guion: script.txt, 191 palabras (versión larga 55–80 s). La de 50 s quedó en script_50s.txt.
- Voz: ElevenLabs "JC - News Broadcaster" (eleven_v4), toma 1 → audio/narration_original.wav (83.8 s).
  Solo se recortaron silencios (tighten_pauses --target 0.28) → audio/narration.wav, voz termina a 78.1 s. words.json alineado.
- Personajes: cast.json (kenta, hana, mama, papa, medico, doctora, jefe). Hoja: out/porygon_cast.png revisada.
- Planos: make_story.py → story.json, 35 planos, 7 lugares. revisar.py sin fallos.
- Decisión: no se dibujan Pikachu ni Porygon; sus nombres van en letreros. TV fijo en rojo/azul, sin parpadeo.
- Falta sonido de sirena (no está en la librería; no se descargó).
- Storyboard revisado en 2 vueltas (letreros, cifras 4,6 y 6:30 en subtítulos: arreglado en scripts/build-video.ts). Mezcla: public/audio/porygon.wav.
- Terminado: out/porygon.mp4 + public/audio/porygon.wav. QA 54.0 (medido 52.3, visual 58). Informe en lab/reports/porygon.md.
