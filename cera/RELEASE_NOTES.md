Separate **Minecraft 1.8.9 / Argentum 1.3.1 / Cera 1.3.1** compatibility port.

- Cera ZIP: **BurntToast_Cera_1.8.9_v0.1.3.zip**. Select this exact filename; selecting the original Iris ZIP does not activate the Cera fixes.
- Iris ZIP: **BurntToast_v0.1.5_.Chocapic13_Toaster_edit.zip**, unchanged Iris build.
- Fix the rejected End noise binding using the recognized gaux4 sampler.
- Add metadata-aware legacy vegetation/water block mappings.
- Remove unsupported darkness/powder-snow controls and set darkness input to zero.
- Clear the scene buffer every frame to prevent previous-frame void trails with layered alpha/add/screen custom skies such as Fatcat. Keep resource-pack skies enabled.
- Fix the white lower-sky polygon by moving scene radiance from colortex1 (hardcoded white clear in this SwanSong version) to unused colortex3 (black clear). All geometry outputs, formats and scene reads move together. Hand mask and lighting LUT buffers stay separate. Remove the ineffective lower-sky recolouring workaround.
- Preserve alpha-one hand masking under standard source-alpha blending; omit unsupported Iris blend properties.

Validated with 792 Cera GLSL links across 9 configurations, 13 OpenGL stale-frame/hand-mask/clear-colour regression cases, and the installed SwanSong property and block-mapping parser. The original Iris ZIP is byte-identical before/after Cera packaging, and its 704 GLSL links and 14 contract checks pass.

This is a prerelease. The user confirmed the per-frame clear removes Fatcat ghosting in Cera v0.1.0. The user confirmed v0.1.2 removes the white polygon and preserves the Fatcat custom sky. Full cross-dimension and performance validation remains incomplete. Synthetic GL tests establish the accumulation mechanism, not a completed visual diagnosis of the reported game scene. No in-game FPS claim is made.

## v0.1.3

- Match the saved original BurntToast minimum illumination value of 0.20 (was 0.08 in the Cera defaults). Keep exposure unchanged.
- Enable Resource-pack Sky mode by default: suppress the native untextured sky draw underneath custom sky layers, addressing the pale overlay. Disable this mode under Atmospherics for resource packs without custom skies.
- The user confirmed in the running Cera client that the sky tint is gone and brightness looks good.
