---
name: motion-graphics
description: Pick the best motion-graphics repo or skill for a described graphic, install it if needed, and make the graphic in the creator's style. Use when the user describes a motion graphic, animation, title, 3D shot, effect or explainer and doesn't say which tool to use, or asks which motion-graphics repo fits a job.
---

# Motion graphics router

Follow [references/before-you-start.md](references/before-you-start.md) to choose Content OS or standalone mode. If a local video manifest exists, resolve the matching profile and use its motion-graphics style, colours, fonts and placement rules. The manifest beats any repo's default look.

## Choose

1. Restate the graphic in one line: what it shows, length, aspect ratio, and whether it sits full-screen or over footage (needs alpha).
2. Score the entries in [references/catalogue.md](references/catalogue.md) against it: match the "Best for" line first, then the output it supports (alpha, 3D, audio sync), then what is already installed. Pick one, plus one combination partner only when the graphic genuinely needs both (e.g. Three.js scene + Postprocessing look, any scene + librosa beat timing).
3. Tell the user the pick and why in one or two lines, and name the runner-up. If nothing in the catalogue fits, say so and use the creator's default stack (HyperFrames).

## Install

Check what is already available before installing: a matching skill in the agent's skills folder, an npm/pip package in the project, or a cloned repo. Install only the chosen entry, only with the user's go-ahead, and from the official repo listed (or, where the catalogue says the URL needs confirming, the repo you confirm by search and show the user first). Install a repo's skills the way its README says; for a library, add it to a fresh project. Never run a repo's install scripts without reading them.

## Make

Follow the chosen repo's own skill or README for structure and rendering. Apply the manifest style on top: palette, fonts, easing, pacing. Render a still of the key frame first and look at it before rendering the full animation. Render with alpha when the graphic goes over footage. Then render, watch the result, fix, and report the file path, the repo used and anything you could not match.

## Learn

When the user gives feedback on a result, add a line to the catalogue entry's "Notes" (what worked, what didn't) so the next pick is better. Add new repos the user mentions as new entries in the same format.
