# MICHours placeholder site

One-page static site for [michours.com](https://michours.com), built with Astro and plain CSS. No cookies, no analytics, no forms.

## Develop

```sh
npm install
npm run dev        # http://localhost:4321
npm run build      # outputs static files to dist/
npm run preview    # serves dist/ locally
```

## Where things live

| File | What it holds |
|---|---|
| `src/config.ts` | Site name, URL, description and the **early-access email address** (used by every mailto link) |
| `src/data/examples.ts` | Fixed example sessions for XLON, XNYS and XTKS. The timeline, table and JSON are all generated from this |
| `src/pages/index.astro` | The page: hero, example, endpoints, how it works, roadmap, footer |
| `src/components/Example.astro` | MIC switcher, 24-hour timeline and JSON panel (works without JavaScript via CSS `:has()`) |
| `src/styles/global.css` | Design tokens for the light and dark themes, plus all styles |
| `public/` | `favicon.svg`, `og.png` (1200×630 social image), `robots.txt` |

The sitemap (`sitemap-index.xml`) is generated at build time by `@astrojs/sitemap`.

### Example data

Hours are regular-session times for an ordinary weekday (Wed 13 Jan 2027, winter time), checked on 2026-12-30 against:

- XLON: LSE *Millennium Exchange and TRADEcho Business Parameters*, SETS-L1 trading cycle (linked from londonstockexchange.com/equities-trading/business-days)
- XNYS: nyse.com/markets/hours-calendars (core trading session)
- XTKS: jpx.co.jp/english/equities/trading/domestic/01.html (morning and afternoon sessions)

If you change the hours, update `CHECKED_AT` in the same file.

## Deploy to Cloudflare (Workers static assets)

`wrangler.jsonc` deploys `dist/` as a Worker with static assets and attaches `michours.com` and `www.michours.com` as custom domains. The zone is already on this Cloudflare account.

```sh
npx wrangler login          # one-time, opens the browser
npm run deploy              # astro build && wrangler deploy
```

On first deploy, Wrangler creates the `michours` Worker and the DNS records for the custom domains. Check https://michours.com once it finishes.

To test on a `*.workers.dev` URL before going live, temporarily remove the `routes` block from `wrangler.jsonc` and run `npm run deploy`.

## Email

The early-access link points to `hello@michours.com`. For it to receive mail, enable **Email Routing** for michours.com in the Cloudflare dashboard (Email → Email Routing), add a custom address `hello@` and forward it to a verified inbox.
