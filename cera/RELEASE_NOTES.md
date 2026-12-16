Separate **Minecraft 1.8.9 / Argentum 1.3.1 / Cera 1.3.1** compatibility port.

- Cera ZIP: **BurntToast_Cera_1.8.9_v0.1.1.zip**. Select this exact filename; selecting the original Iris ZIP does not activate the Cera fixes.
- Iris ZIP: **BurntToast_v0.1.5_.Chocapic13_Toaster_edit.zip**, unchanged Iris build.
- Fix the rejected End noise binding using the recognized gaux4 sampler.
- Add metadata-aware legacy vegetation/water block mappings.
- Remove unsupported darkness/powder-snow controls and set darkness input to zero.
- Clear the scene buffer every frame to prevent previous-frame void trails with layered alpha/add/screen custom skies such as Fatcat. Keep resource-pack skies enabled.
- Fade the basic lower sky away from Toaster's bright horizon toward a restrained blue-gray void colour, with darker nights. Textured resource-pack sky layers are retained.
- Preserve alpha-one hand masking under standard source-alpha blending; omit unsupported Iris blend properties.

Validated with 704 Cera GLSL links across 8 configurations, OpenGL stale-frame/hand-mask regression cases, and the installed SwanSong property and block-mapping parser. The original Iris ZIP is byte-identical before/after Cera packaging, and its 704 GLSL links and 14 contract checks pass.

This is a prerelease. The user confirmed the per-frame clear removes Fatcat ghosting in Cera v0.1.0. This v0.1.1 follow-up adjusts the white lower sky; its appearance still needs confirmation in-game. Synthetic GL tests establish the accumulation mechanism, not a completed visual diagnosis of the reported game scene. No in-game FPS claim is made.
