# Project conventions

- Use the user-requested `UILPX` branch for current design work; do not create `codex/*` branches for this project.

- Write all team-facing documents, code comments, docstrings, schematic notes, PCB labels, review notes, and commit messages in English.
- Continue communicating with the requesting user in Chinese unless they ask otherwise.
- Preserve exact part numbers, identifiers, URLs, electrical values, and technical meaning when translating.
- Label historical documents with their original version/date; translating them does not update their engineering or procurement status.
- Keep vendor originals intact. If an original contains non-English technical content needed by the team, provide a clearly identified English companion rather than altering source evidence.
- Keep native KiCad files and local libraries together. Do not run generators that overwrite manual edits without inspecting their inputs and outputs.
- The implemented v0.3 schematic is under Robot_V1/v0.3; Robot_V1/review/V03_* remains the historical proposal. The root Robot_V1 PCB is an earlier v0.2 draft and does not match v0.3. Verify the current project before making changes.

## 3D printing

- For new and repeat prints, turn off the model brim and skirt (`brim_type=no_brim`, `skirt_loops=0` in Bambu Studio). Check these settings when reusing a saved plate and reslice if needed.
- Start with supports off. Choose a print orientation that keeps overhangs and bridges printable. If a feature still needs support, limit support to that area.
