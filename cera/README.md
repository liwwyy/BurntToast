# BurntToast — Cera 1.8.9 edition

By liwwyy. This is a separate port of BurntToast Iris v0.1.5 for Minecraft 1.8.9,
Argentum 1.3.1 and Cera 1.3.1 (SwanSong 1.3.6-175-gec54224).

Select `BurntToast_Cera_1.8.9_v0.1.3.zip` in Cera's shader menu. Iris users should
use the original BurntToast release asset instead. Cera releases use independent
`cera-v…` tags and versions. Never substitute this ZIP for the Iris build.

Changes: standard sampler binding for End noise, legacy vegetation mappings,
explicit zero input for unsupported darkness, removal of irrelevant status
controls, and per-frame scene clearing to prevent stale void/sky accumulation. Scene radiance
uses colortex3: installed SwanSong clears colortex1 to hardcoded white and
ignores the shader clear-colour directive. colortex3 clears to black, preventing
uncovered void pixels from becoming a white polygon. The temporary lower-sky
recolouring workaround has been removed.
Fatcat has layered alpha/add/screen custom skies, making uncleared scene data
particularly noticeable. This fix retains custom skies; it does not modify the
resource pack. It cannot correct an upstream custom-sky renderer defect.

Hand masks retain independent alpha 1 on their output, while scene alpha stays
texture-derived. This supports vanilla source-alpha blending without Iris's
per-attachment blend properties. Native 1.8.9 has one held-item slot, no offhand.

Build: `python cera/build.py`; build/install: `python cera/build.py --install`.
Validate: `python cera/check.py` and `python cera/render_checks.py`.
On the development machine, `python cera/check_loader.py` also exercises the
installed Cera/SwanSong parser. The source is staged from root shaders/ and
adapted only in a temporary directory. Root Iris shaders and package.py are not
edited. Both variants have distinct ZIP filenames and checksums.

Credits remain Chocapic13, CH Motion V4, YoFPS, Complementary and Sildur as detailed
in CREDITS.txt and the bundled upstream licenses. No Cera or SwanSong source is
redistributed in this pack. Test in all three dimensions; compilation alone is
not proof of visual correctness or performance.

Cera v0.1.2: the Fatcat void ghosting and white polygon fixes were confirmed
in-game by the user. Other texture packs/dimensions still need normal visual
regression coverage. The Iris package remains byte-identical to v0.1.5.

v0.1.3 uses the saved original BurntToast minimum-light value of 0.20.
Resource-pack Sky is on by default to avoid adding native sky haze underneath
Fatcat. Turn it off under Atmospherics when using packs without custom skies.
Exposure, sky texture brightness and Iris source files remain unchanged.

The user confirmed the v0.1.3 sky tint and brightness changes in-game.
