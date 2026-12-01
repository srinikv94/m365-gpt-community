# Reviewing the light learning library

This redesign replaces the dark promotional dashboard with a warm light canvas, forest-green actions, serif headings, numbered learning rows and quieter support surfaces. The same theme extends to lessons, labs, interviews, scripts, catalog and guided incidents.

![Desktop preview](previews/learning-library-desktop.jpg)

![Phone preview](previews/learning-library-mobile.jpg)

## What stays functional

The existing 16 modules, 10 playbooks, 12 script examples, 22 catalog areas and 3 guided scenarios remain authored data. Lesson/lab progress uses the same browser storage key. No tenant access, account requirement, build system, API dependency or deployment configuration is introduced. Icons are bundled locally with their MIT license.

The phone menu preserves every destination while giving controls more space. Keyboard users get a skip link, visible focus, current-page navigation, filter pressed states, Escape dismissal and arrow-key lesson tabs.

## A branch and PR in plain language

1. **Branch:** `design/light-learning-library` holds this proposed version separately from `main`.
2. **Commit:** a named snapshot records the changes. Its DCO sign-off identifies the contributor using the repository's required contribution declaration.
3. **Draft pull request:** a review page compares this branch with `main`. Review its **Files changed** tab, screenshots and automated checks. A PR does not publish the site.
4. **Review:** try search, a module, a lab, an interview and a guided incident on desktop and phone. Request changes in the PR if something needs adjustment.
5. **Merge:** accepting the PR puts changes into `main`. GitHub Pages may publish that version according to repository settings, so merge only after explicit maintainer approval.

Do not merge merely because CI is green. CI validates the content and engine; screenshots and hands-on review validate the interface.

## Local preview

Run `python -m http.server 4174 --bind 127.0.0.1` from the repository and open `http://127.0.0.1:4174/`. This is a local preview, not a public deployment.

## Validation

- `python scripts/build_cases.py --check`
- `python -m unittest discover -s tests -v`
- `python scripts/check_repo_safety.py`
- `node --check app.js`
- `node --check guided/engine.js`
- `node tests/test_guided_engine.mjs`
- Browser checks for support search, learning filters, saved lab progress, interview controls, script copying, catalog filtering, guided back/export/notes, mobile menu and keyboard tabs.

See `design-qa.md` for comparison details and limitations. No changes to `main`, Pages settings or deployment workflows are part of this proposal.
