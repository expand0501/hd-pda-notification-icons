# HD PDA Notification Icons

Goal: high-resolution versions of the base game's PDA notification pictures (Expand's request 2026-12-13).

## Decisions
- No scripts, no MCM, no replaced files: one new sheet `textures/ui/ui_hdpni_icons.dds` and one description
  `configs/ui/textures_descr/zzzz_hdpni_icons.xml` that redefines the vanilla texture ids. The engine loads every
  `textures_descr/*.xml` (`MainMenu.cpp`) and the last definition of an id wins (`UITextureMaster.cpp`), hence `zzzz_`.
- Covers the 83x47 ids of `ui_actor_newsmanager_icons` and `ui_icon_news_trx`, 9 achievement ids (121x121, square) and 5
  `ui_iconsTotal` ids. Left out: `ui_inGame2_upgrade_unavailable` (not a picture), blank ids `ui_icon_news_deth` / `_all`,
  the faction ids `ui_inGame3_ico_*` / `4_ico_*` themselves, Meeker and Griffith (portrait mods).
- **One mip level on purpose**: with mips, `texture_lod` >= 2 halves the loaded size while the rects stay in full-size
  pixels, so every icon would show the wrong area. Because of that the size is 3x (252x143), not 4x: less aliasing at 1080p.
- Achievement and faction pictures are cut from the larger versions the game has (121x121, 127x56). The frame is
  redrawn as clean corner brackets, on every picture (Expand's request 2026-12-13).

- 25 item ids too blurry to upscale are Blender renders of vanilla Anomaly models on game textures (`tools/render_items.py`,
  scene per picture; `SAME` in `tools/sheet.py` = ids that share one). Same subject as the original where a model exists;
  changed: Radiotechnika (radio, wire, boards), leatherman (the game's model is the closed pouch), PDA (Anomaly's model).
- The renders get a painted look in `tools/style.py` (2D): background moved towards the colours of the original's border (`TINT` in `sheet.py`), item in
  its own hue with strokes and dark contours (Expand's request 2026-12-13: closer to the original pictures).
- Each item scene has its own background surface, a game texture close to what the original shows (Expand's request
  2026-12-13); only money, case and PDA pictures share one between their ids.
- Suit pictures: actor models frozen in the game motion `cut_scene_idle_0` (crossed arms, Expand's pick 2026-12-13).
- 33 pictures Expand marked as bad (2026-12-13) are not upscales any more: `tools/render_people.py` (cut-out renders of characters,
  Mi-24, bloodsucker, hill) + `tools/compose.py` (backgrounds from game pictures, larger versions of the subject, level maps, all per id).
  `sheet.py` takes `render/comp/<id>.png` first. Recognizable faces matter most: use the character's own model, painted look kept light
  (`art()` in `compose.py`: strokes, contours, colours towards the original; a quarter of the unpainted picture stays. Expand's request 2026-12-13).
  Vano and Flint have no model in Anomaly (their `ui_actor_portrets` pictures, half upscaler, half plain). The drone has no model: built in the script.
  Who is who was matched by eye (Uncle Yar in `Zamanchiviy_biznes`, Garik in `Razgovor_s_glazu_na_glaz` are the least sure).
- "ГРЕХ" on the Absolver picture is drawn with a font in `compose.py`.
- Names on the Freedom, Duty, Monolith, Army and Renegades patches are drawn with fonts in `tools/patches.py` (Expand's request
  2026-12-13: readable text); the first two and Renegades take the emblem from `act_faction_badges_tfw*.dds` (textures_act).
  Freedom reads "ВОЛЯ" because the game's own patch does.

## Rebuild
Work folder `reports/pda-hd` (generated). Needs `external/unpacked/textures_ui` (textures_ui.db0) and `external/realesrgan`.
1. `python tools/prep.py`  2. in the work folder: `realesrgan-ncnn-vulkan.exe -i in -o out -n realesrgan-x4plus -s 4 -m <models>`
3. Item renders: `external/blender/blender.exe --background --python tools/render_items.py -- <picture name>`, one per run;
   then once with the name `masks` (item silhouettes, light run).
   Needs `external/unpacked/anomaly` (meshes (only `meshes/monsters`), meshes_weapons/dynamics/actors, textures, textures_actors/concrete/metal/stone/weapons dbs).
   Ask Expand first: Blender loads coincided with PC crashes on 2026-12-13; keep the denoiser off.
4. Marked pictures: `blender.exe --background --python tools/render_people.py -- <names>` (dict `S`, several per run), then `python tools/compose.py [id part]`; faction patches: `python tools/patches.py [id part]`.
5. `python tools/pack.py` (`tools/sheet.py` = before/after contact sheets)

## Related installed mods
- PDA Message Portrait Size (ours): enlarges the notification picture, where the gain shows most.

## Open items
- Expand confirmed the pictures of 0.7.4 (same as 1.0.0) tested in game (2026-12-13). Other mods' windows that draw these ids
  unstretched would show them 3x too big.
- Not checked: whether a non-GAMMA mod in Expand's build redefines the same ids (ours wins by file name unless its name
  sorts later). gamma-main and dev2: spot-checked ids, none redefined.
- 1.0.1 (patch lettering) not checked in game yet.
