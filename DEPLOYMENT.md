# Deploying the frontend to cPanel (resume.harshchaudhary.com.np)

The backend stays on your local machine — this only covers the static frontend.
Since the app uses hash-based routing (`#/dashboard`, `#/results/...`), there is
**no server-side rewrite rule to configure** — every route lives after the `#`
and never touches the server. A plain static file upload is all that's needed.

## How this actually works

The deployed page still talks to `http://localhost:8000` by default (see
`frontend/.env.example`). In a browser, `localhost` always resolves to *the
machine the browser itself is running on* — so:

- ✅ Works: you open `resume.harshchaudhary.com.np` on the same PC that has the
  backend (`uvicorn`) running.
- ❌ Doesn't work: opening it from your phone, a different computer, or anyone
  else — there's nothing at `localhost:8000` on their machine.

That's expected for a "backend stays local" setup, and is fine for a personal
demo. If you ever want it reachable from elsewhere, run a tunnel (e.g.
`ngrok http 8000` or a Cloudflare Tunnel) and set `VITE_API_ORIGIN` to that
tunnel's URL before building (see below) — no other code changes needed.

## 1. Build

From `frontend/`:

```bash
npm install
npm run build
```

This produces `frontend/dist/` — a handful of static files (`index.html`,
`assets/*.js`, `assets/*.css`). That's the entire deployable artifact.

To point the build at something other than `localhost:8000` (a tunnel URL, for
example), create `frontend/.env.production.local` first:

```env
VITE_API_ORIGIN=https://your-tunnel-url.example.com
```

then run `npm run build` again. Skip this step entirely for the normal
same-machine setup — the default already points at `localhost:8000`.

## 2. Upload via cPanel File Manager (or FTP)

1. In cPanel, confirm the subdomain `resume.harshchaudhary.com.np` exists
   (**Domains → Subdomains**) and note its **document root** folder (something
   like `public_html/resume` or `resume.harshchaudhary.com.np`).
2. Open **File Manager**, navigate to that document root, and delete any
   placeholder `index.html` that's there by default.
3. Upload the **contents** of `frontend/dist/` (not the `dist` folder itself —
   `index.html` and the `assets/` folder should sit directly in the document
   root). File Manager's "Upload" accepts a zip you can extract in place, which
   is usually faster than uploading files one by one:
   ```bash
   cd frontend/dist
   zip -r ../deploy.zip .
   ```
   Upload `deploy.zip`, then use File Manager's **Extract** option, then delete
   the zip.
4. Visit `https://resume.harshchaudhary.com.np` — you should see the marketing
   landing page.

Same steps for any future update: rebuild, re-zip, re-upload, extract, overwrite.

## 3. Backend CORS

Already handled in code — `backend/app/config.py`'s `CORS_ORIGINS` includes
both `https://` and `http://` for `resume.harshchaudhary.com.np`, so the
backend will accept requests from the deployed page once it's running.

## 4. Optional: `.htaccess`

Not required for routing (hash-based routing needs none), but if cPanel's free
AutoSSL is enabled and you want to force HTTPS, drop this in the document root
alongside `index.html`:

```apache
RewriteEngine On
RewriteCond %{HTTPS} off
RewriteRule ^(.*)$ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]
```
