[Awesome Ramsey Numbers](../README.md)

# Publishing the website

The website is a static folder of four files plus a share image. It has no build step or server code, and any static host can serve it. The repository stays private until launch. The Pages workflow runs only when started by hand, so merging to main publishes nothing.

## Before launch

1. Publish the Lean sources and the certificate behind [this project's results](../ours/README.md), or say there when they will appear.
2. Upload `assets/social-card.png` as the repository's social preview, under Settings → General.
3. If the site will not live at `https://jackal092927.github.io/awesome-ramsey-numbers/`, change `SITE` in `scripts/progress.py` and run `python3 scripts/progress.py --write`. That rewrites the share-card tags in `site/index.html` and the links in the README.

## Option A: GitHub Pages from a public repository (recommended)

This option costs nothing. Contributors need a public repository anyway, to open issues and pull requests, and the workflow already exists. The address will be `https://jackal092927.github.io/awesome-ramsey-numbers/`.

```sh
gh repo edit jackal092927/awesome-ramsey-numbers --visibility public --accept-visibility-change-consequences
gh api -X POST repos/jackal092927/awesome-ramsey-numbers/pages -f build_type=workflow
gh workflow run pages.yml --repo jackal092927/awesome-ramsey-numbers
```

To deploy on every change to main, restore the `push` trigger in [pages.yml](../.github/workflows/pages.yml). On the free plan, GitHub Pages needs a public repository. Paid plans can publish from a private one, but the site itself is still public.

## Option B: Cloudflare Pages, with the repository still private

Use this option if the site should go live before the repository opens. Direct upload sends the built folder and needs no access to GitHub. The free plan serves static files without a bandwidth charge. The address will be `https://<project>.pages.dev`.

```sh
python3 scripts/progress.py
rm -rf _site && mkdir _site && cp site/* _site/ && cp assets/social-card.png _site/
npx wrangler login
npx wrangler pages deploy _site --project-name awesome-ramsey-numbers
```

Netlify and Vercel offer the same model on free tiers with their own subdomains.

## A domain of your own

A free subdomain such as github.io or pages.dev is enough to post the site. A short name of your own costs about 10 USD a year for a .org, and Cloudflare Registrar sells domains at cost. Both hosts above serve a custom domain with HTTPS for free. Free-domain services such as is-a.dev or eu.org require manual approval and are meant for personal sites, so they are not recommended here.

## Preview without publishing

- `python3 -m http.server -d site 8000` serves the site at http://localhost:8000.
- `python3 scripts/bundle.py` writes a single offline HTML file to `dist/`, which can be sent by email.

## How others take part

- The **Report a bound** issue form asks for the claim, the source, the date it first appeared and the evidence.
- Pull requests follow the [evidence guide](../CONTRIBUTING.md). CI checks the data and the generated files.
- Enable Discussions for questions that are not about a specific bound.
