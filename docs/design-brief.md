# AI Arthur — realistic portrait and conversation console

## Concept
Arthur's realistic digital double is the visual host. A live conversation console is physically and visually linked to the portrait, making the AI chat the primary way to explore the person and work.

## Requirements checklist
- [x] Build the portrait with the installed Blender desktop application through deterministic Python automation.
- [x] Replace the stylized bust with realistic human anatomy, textured skin, detailed eyes, and a shirt bust.
- [x] Remove the goatee completely; use no beard, moustache, hair, or facial-hair asset.
- [x] Guide the bald silhouette and proportions with Arthur's public GitHub portrait; describe the result honestly as an interpretation, not a scan.
- [x] Export a self-contained browser GLB and retain the editable `.blend` plus build script.
- [x] Make the portrait the dominant above-the-fold feature on desktop and mobile.
- [x] Integrate a complete, collapsible conversation console without turning chat into a hidden modal.
- [x] Preserve starters, streaming, cancellation, retry, reset, follow-ups, job-fit composition, and availability states.
- [x] Preserve experience, case studies, interests, soundtrack, résumé, and contact content below the hero.
- [x] Responsive layout, keyboard access, reduced-motion behavior, no horizontal overflow.

## Reference feature → implementation
| Reference feature | Approach |
| --- | --- |
| Bald head with an oval cranium | MPFB male human base with subtle oval-head and width targets; no hair geometry |
| Clean-shaven jaw | CC0 middle-age male diffuse skin with no stubble or beard overlay; no facial-hair meshes |
| Blue-gray eyes | CC0 high-poly eyes with a blue iris map and transparent cornea |
| Narrower jaw and chin | Restrained chin width and height target adjustments |
| Straight, defined nose | Small depth and width target adjustments rather than an attached primitive |
| Neutral, approachable expression | Natural MPFB rest face; no exaggerated smile or mouth opening |
| Casual engineering portrait | CC0 blue button-up shirt cropped into an upper-torso bust |

## Scale and layout
Real-world model units: the exported head-and-shoulders bust is approximately 0.49 m high after cropping and centering. Blender is Z-up and faces -Y; glTF converts to Y-up and +Z forward. The browser perspective camera frames the full crown with a small safety margin.

Desktop: the portrait fills the first viewport. Minimal identity copy sits over the left edge, while a 402 px translucent console docks to the right. Closing the console reveals an immediate "Talk to Arthur" launcher and gives the portrait the full stage. Tablet retains the same composition with narrower overlays. Mobile uses compact identity copy, a 68 svh portrait, then an 88 svh inline console.

## Palette and materials
- Background: #080D10 with blue-green radial studio depth and a restrained technical grid.
- Text: #F1F0E9; secondary #94A3A5; connection accent #B8F5D0.
- Arthur · Skin: CC0 diffuse texture, roughness 0.58, nonmetallic.
- Arthur · Blue eyes: CC0 eye texture with alpha cornea, roughness 0.20.
- Arthur · Midnight shirt: CC0 diffuse and normal textures, roughness 0.82.
- All exported materials have meaningful names and embedded WebP images.

## Light and atmosphere
Blender review: warm area key, cool fill, crown rim, AgX color management. Browser: ACES tone mapping, warm directional key, cool fill, mint rim, local Lightformer environment, soft contact shadow. The GLB carries no lights or baked studio illumination.

## Main review views
Blender: front, three-quarter, side, and close-up in `docs/review/realistic-*.png`. Browser: desktop console, portrait-only focus, rotated portrait, active chat response, mobile intro, mobile portrait, and mobile console. The review found and fixed overexposure, missing eye alpha, a double child-transform offset, and tight crown framing.

## Character and interaction spec
- Anatomy: continuous MPFB human mesh, realistic head-to-neck-to-shoulder proportions.
- Hierarchy: Arthur · Skin parent with Arthur · Eyes and Arthur · Shirt children.
- Idle: very small vertical drift and subtle head movement; pointer-influenced gaze direction through whole-bust rotation.
- Chat state: pending/streaming responses increase attentiveness and switch status copy to listening/thinking.
- Input: drag to orbit, wheel/pinch to zoom within narrow limits, reset-view button. No content requires 3D interaction.
- Reduced motion: automatic idle and pointer response stop; manual orbit and chat remain available.

## Conversation console
The existing `ChatPanel` remains mounted when the console is closed, preserving an in-progress conversation. Its generation state drives portrait status through `onBusyChange`. Console close/open controls are keyboard accessible and have explicit labels. Starter prompts, message thread, follow-ups, composer, soundtrack, reset, retry, stop, disclosure, and contact links remain intact.

## Editable assets
The `.blend` is the source of truth. `blender/build_realistic_portrait.py` regenerates the model and review renders. The GLB is static; browser idle/gaze motion is implemented in Three.js and is not claimed to be stored in the GLB.

## Performance budget
The GLB is about 5 MB, contains three meshes and three named materials, and embeds four WebP images. DPR is capped at 1.75, with one shadow-casting key light. No runtime requests depend on MPFB or the source asset pack.

## Routing and sources
- Blender: MPFB human anatomy, face shaping, eyes, shirt, UV textures, cropping, subdivision, and review renders. These need realistic organic form and stable exported geometry.
- Three.js: live lights, environment, camera controls, portrait motion, responsive presentation, and chat-state reactions.
- Existing Next.js: profile content and production AI backend remain unchanged.
- MPFB official Blender extension: GPL add-on used as a geometry generator.
- MakeHuman System Assets: CC0 skin, eyes, and shirt, documented in `docs/credits.md`.
- Arthur's public GitHub portrait: user-named modeling reference, not shipped on the public site.
