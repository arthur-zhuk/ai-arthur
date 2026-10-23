# Portrait credits

- Reference portrait: Arthur Zhuk's public GitHub profile image, supplied by the repository owner as the modeling subject. Source: https://github.com/arthur-zhuk (avatar downloaded from avatars.githubusercontent.com/u/5507707). Used only as a modeling reference; it is not shipped on the public site.
- Realistic base geometry: generated in Blender 4.3.2 with the official MPFB extension, using `blender/build_realistic_portrait.py`. MPFB is a GPL Blender add-on; the generated human geometry is project-owned. The project-local add-on profile is not required by the website at runtime.
- Skin, eyes, and shirt: MakeHuman System Assets, released as CC0. Source: https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html. Specific assets: `middleage_caucasian_male` skin, `high-poly` eyes with the `blue` eye texture, and `male_casualsuit01` shirt. No hair or facial-hair asset is used. The exported GLB embeds reduced WebP textures and needs no external asset requests.
- Source and export: editable `blender/arthur-realistic.blend`; browser model `public/models/arthur-head.glb`. The portrait is a photo-guided interpretation from one small reference image, not a biometric scan.
- Browser rendering: Three.js, React Three Fiber, and Drei, using the repository's existing dependencies.
- Review images in `docs/review/` are generated project artifacts, not external assets.
