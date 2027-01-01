# Git Verified

Run `node build.mjs` here with Node 22 or newer. Serve `public/` locally
with `python3 -m http.server 8080 --bind 127.0.0.1 -d public`.
No package install or changes to Git’s build are needed.

## Publishing a result

Prepend a row to `log` in `build.mjs` alongside the verification change.
Use a short plain sentence, `current` for that deployment’s commit and
a report path relative to `experiments/blob/evidence/`, then a required milestone key from `roadmap.mjs` (including legacy keys in `includes`). The report directory identifies the package containing `src/lib.rt`. Map exceptions explicitly in `legacy`. Once published,
replace `current` with that full commit ID on the next edit to pin it.
Local previews default to the sanitized verified-git tip. For a new result set VERCEL_GIT_COMMIT_SHA to the queued public revision before building. Never substitute a private commit.
Keep evidence accessible at `#evidence`, `#evidence-<topic>` and `#check-<id>`.
The overview and expanded examples have no link rows.
Review the examples and limits in `roadmap.mjs` separately. Only mark a
goal complete with named published checks demonstrating that exact outcome.
Keep existing IDs so old bookmarks still open the right example or record.

The build checks labels, full revisions, paths and duplicate targets.
Run `node verify.mjs <public-sha>` in a full checkout to validate counts, ancestry and every source and evidence path against the intended public revision. Check the claims separately.
Preview at phone and desktop widths and tab through the links.

Vercel project `gitverified` uses the public nuanced-dev/git fork, production
branch `verified-git`, root `experiments/site` and no outside files.
Push through the fork workflow. Check the automatic deployment against
the pushed SHA before considering any manual retry. Only `public/` ships.
Canonical and sharing URLs use https://gitverified.dev/.
IBM Plex Mono Latin comes from @fontsource/ibm-plex-mono under the
[Open Font License](assets/font-license.txt).

## Command map

Open /#map. Run `node commands.mjs --write` from this directory in a full
checkout after changing the Git pin. Keep git.c order, aliases and helpers.
The final cross fills the grid and is excluded from the name count.
Review the selected operations in map.mjs against published evidence before
adding a highlight. A comparison must exercise the candidate operation.
Running Git as the reference alone does not qualify. Build and verify as above.
