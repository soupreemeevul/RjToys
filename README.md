# RJ Custom Toys

The public gallery and a private mobile editor run as one Django application.
The original five photos are imported once, on the first migration. The public
addresses `/`, `/index.html`, `/workbench.html`, `/contact.html` and the original
`/images/*.jpg` links still work.

## Local setup

Use Python 3.12–3.14 and [uv](https://docs.astral.sh/uv/). From the checkout:

```bash
uv sync --locked
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver 127.0.0.1:8000
```

`--locked` installs the versions in `uv.lock` without updating them. `migrate`
prepares SQLite and imports the originals. `createsuperuser` prompts privately
for the first editor account. There is no default login or public registration.

Open [the gallery](http://127.0.0.1:8000/) or [the editor](http://127.0.0.1:8000/admin/).
The local server listens on this computer only. Stop it with Ctrl+C.
Serve the application, **never the checkout directory**: `data/` is private.

## Posting from an iPhone

1. Open `/admin/` in Safari, sign in, and optionally use **Share → Add to Home Screen**.
2. Tap **Add a photo**. Take a picture or pick one from Photos.
3. Enter a title, optional caption and gallery. Add a visual description for screen readers.
4. Tap **Save & preview**. This saves a private draft. **Publish** makes it public.
5. **Edit** can replace a picture or update its caption. Edits to published entries
   go live when saved. **Mark complete** moves a workbench entry to Completed customs.
   **Unpublish** returns it to drafts; it can be published again.

Photos can be HEIC/HEIF, JPEG, PNG or WebP up to 25 MiB and 50 megapixels. The
server rotates, resizes to at most 1800 pixels on the long edge, and saves a JPEG
without camera metadata. Keep original full-resolution photos separately.

## Docker Compose

The container runs Gunicorn as an unprivileged user. Startup applies migrations.
The `gallery-data` volume has its own database and login, separate from local `data/`.

```bash
docker compose config --quiet
docker compose up --build -d
docker compose logs web
docker compose exec web python manage.py createsuperuser
```

Use `sudo docker compose` where required by the host. Stop a local development
server on port 8000 first. The published port binds only to `127.0.0.1`.
Rebuild or recreate the web container after a test upload and confirm the post
survives. Keep the same Compose project name and volume. `down -v` deletes data.

### Codsworth: first cutover behind the existing HTTPS tunnel

Codsworth has a separate `~/rjtoys/compose.yaml`, an Nginx `website` service
serving `site/`, and a `tunnel` service. Keep `site/` on the original static
revision. Place this checkout in `~/rjtoys/gallery` alongside it. From `~/rjtoys`:

```bash
bash gallery/deploy/codsworth.sh stage
bash gallery/deploy/codsworth.sh account
bash gallery/deploy/codsworth.sh activate
```

Run one step at a time. `stage` builds the app, runs tests, starts it privately
on loopback port 18080, and checks the proxy config. `account` creates a staff
login interactively. `activate` installs a Compose override and recreates only
Nginx. It rolls back if port 8080 fails the editor check. Verify the public site
and `/admin/` after cutover. For manual rollback, run
`bash gallery/deploy/codsworth.sh rollback` from the same directory.

Once activated, run Compose commands from `~/rjtoys` and substitute **gallery**
for **web** in the backup examples below. Nginx still answers to the existing
tunnel. It forwards the original HTTPS scheme and allows 25 MiB uploads.

### Other HTTPS tunnel deployments

- Keep the old site running until the new origin is verified. Confirm which Docker
  network the tunnel uses. A tunnel in a separate container needs a shared private
  network and a service address such as `http://web:8000`; its own `localhost`
  points to the tunnel container.
- Set `RJ_PUBLIC_HOST=rjcustomtoys.com` in the deployment's untracked `.env`
  and recreate the web service. Use the hostname only, without scheme or path.
  This enables secure cookies, HTTPS redirects and HSTS for that hostname only.
- Only the trusted proxy should reach the origin. Preserve the original Host,
  set `X-Forwarded-Proto: https` and pass Cloudflare's verified client IP.
  Bypass edge caching for `/admin/*` and `/images/*` so unpublished images
  cannot be served from a previous cache. Purge any older static copies on cutover.
- Configure `www` at the edge with DNS, TLS and a redirect to the canonical hostname.
  Test the editor, sign-out, a draft, the public pages and the email link over HTTPS.
  To roll back the first cutover, route the tunnel back to the old site and retain
  the new volume.

## Backup and recovery

SQLite holds titles, captions, publishing state, optimized photos, users and sessions.
Use SQLite's online backup rather than copying a live database. The command refreshes
one snapshot in the data directory. Copy it to private storage on another machine.
Keep database backups and signing keys out of Git.

```bash
docker compose exec web python manage.py backup
mkdir -p -m 700 ~/backups/rj-custom-toys
docker compose cp web:/data/backup.sqlite3 ~/backups/rj-custom-toys/gallery-$(date +%F-%H%M%S).sqlite3
```

For a non-Docker installation use `uv run python manage.py backup` and copy
`data/backup.sqlite3`. To rehearse recovery with a saved snapshot on the workstation,
set `snapshot` to its path, then use a **fresh** directory:

```bash
export RJ_DATA_DIR="$(mktemp -d)"
install -m 600 "$snapshot" "$RJ_DATA_DIR/gallery.sqlite3"
uv run python manage.py migrate
uv run python manage.py runserver 127.0.0.1:8001
```

Verify sign-in, private drafts, titles and actual images on port 8001. Stop the
server and `unset RJ_DATA_DIR` to return to the normal database. A fresh directory
generates a new signing key, so old browser sessions must sign in again.
For Docker recovery, restore the verified database as `/data/gallery.sqlite3` in a
fresh volume owned by UID/GID 10001 before starting the service. Keep the old
volume until verification succeeds.

## Checks

```bash
uv run python manage.py check
uv run python manage.py test
uv run python manage.py makemigrations --check --dry-run
```

These use an isolated test database for the gallery tests. They cover the original
links, access controls, draft visibility, image processing and publishing workflow.
