# Git Verified

Run `node build.mjs` here with Node 22 or newer. Serve `public/` locally
with `python3 -m http.server 8080 --bind 127.0.0.1 -d public`.
No package install or changes to Git’s build are needed.

## Publishing a result

Prepend a row to `log` in `build.mjs` alongside the verification change.
Use a short plain sentence, `current` for that deployment’s commit and
a report path relative to `experiments/blob/evidence/`. Once published,
replace `current` with that full commit ID on the next edit to pin it.
Local previews use HEAD, so new links work online after the push.
Update the limits, remaining work and test link as needed.

The build checks labels, full revisions, paths and duplicate targets.
Check the linked files and claims against the public evidence separately.
Preview at phone and desktop widths and tab through the links.

Vercel project `gitverified` uses the public nuanced-dev/git fork, production
branch `verified-git`, root `experiments/site` and no outside files.
Push through the fork workflow. Check the automatic deployment against
the pushed SHA before considering any manual retry. Only `public/` ships.
Canonical and sharing URLs use https://gitverified.dev/.
IBM Plex Mono Latin comes from @fontsource/ibm-plex-mono under the
[Open Font License](assets/font-license.txt).
