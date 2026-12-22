# 3D Shorts · «Кнехт» (cinematic cutaway)

Всё считается в GitHub Actions, локально ничего не рендерится.

- `text/knecht.txt` — утверждённый текст диктора.
- `tools/voice.py` + workflow **voice** — озвучка через VoiceGen (шаблон «ПЛАНЕТА»), результат коммитится в `audio/`.
- `src/` — сцены Blender/Python: `common.py` (сцена, примитивы, мир, океан), `materials.py`,
  `ropes.py` (восьмёрка, бухта), `ship_modern.py` (сухогруз, кнехт, набор под баком),
  `ship_old.py` (парусник, битенг), `figure.py` (матрос), `shots.py` (кадры и движения), `render.py` (вход).
- workflow **stills** — матрица: стиллы S1–S8 и куски движения M1/M2 → контактные листы и mp4 → релиз `stop2-N`.

Команда одной задачи (так её запускает `tools/render_job.sh` на раннере):

    blender -b -noaudio -P src/render.py -- --shot S4 --out out/S4.png --samples 96 --res 1080x1920
    blender -b -noaudio -P src/render.py -- --motion M1 --frames 0-11 --out out --samples 24 --res 540x960

Рендер: Cycles на CPU (раннер 4 ядра / 16 ГБ, без GPU), OpenImageDenoise, AgX.
