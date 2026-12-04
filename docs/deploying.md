# Deploying TestPortal

The server runs the Docker image with uwsgi on port 8000 behind nginx, which terminates TLS. On start, `docker/docker-entrypoint.sh` installs requirements, applies migrations and collects static files.

This page covers the settings the server needs, what to check before a restart, how to roll back, and how to confirm the site works afterwards.

## Environment variables

Set these in the server's environment (or the `.env` file next to `docker-compose.yaml`). Compose passes only the variables listed in `docker-compose.yaml` to the container.

| Variable | Production value | Notes |
|---|---|---|
| `SECRET_KEY` | A long random string | Must not be the compose default `change-me-in-env`. Changing it logs everyone out. |
| `DEBUG` | unset or `false` | Defaults to `false`. Never `true` on the server: debug pages show tracebacks and settings to anyone. |
| `ALLOWED_HOSTS` | `beta-testportal.aquaveo.com` | Comma-separated. Must include the Host header nginx forwards. With `DEBUG` off, any other host gets 400. |
| `CSRF_TRUSTED_ORIGINS` | `https://beta-testportal.aquaveo.com` | Browser logins and saves fail with 403 without it. |
| `PUBLIC_BASE_URL` | `https://beta-testportal.aquaveo.com` | Used in the examples on `/help/uploading-results/`. Defaults to `http://localhost:8000`. |
| `CORS_ALLOWED_ORIGINS` | Only origins that need browser access to the API | Leave `CORS_ALLOW_CREDENTIALS` unset. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | The PostgreSQL connection | Unchanged by recent work. |

Server errors are written to the container's stderr. Read them with `docker logs <container>`. A request whose host isn't in `ALLOWED_HOSTS` gets 400 and an `Invalid HTTP_HOST header` line there.

## Before restarting

Restarting pulls the latest image, so check these first.

1. Confirm every variable in the table above on the server. Pay special attention to `ALLOWED_HOSTS`: if it is empty today, the site has only been working because `DEBUG` was on.
2. Confirm nginx forwards the original host: `proxy_set_header Host $host;`.
3. Note the image you are running now, so you can return to it:

   ```bash
   docker ps --format '{{.Image}}' --filter name=server
   docker image inspect <image> --format '{{.Id}}'
   ```

4. Tell testers when the restart will happen. API writes without a token (including `curl -u user:password`) stop working at the restart. Point them to `/api-token/` to get a token and to `/help/uploading-results/` for the instructions they and their Claude sessions follow.

## Rolling back

Start the previous image (by tag, or by the image id you noted) with the same environment. The `authtoken` migration only adds a table for API tokens, so it is safe to leave applied when running older code.

## Recommended nginx change

`/accounts/login/` and `/admin/login/` have no rate limit, and usernames are visible to anonymous readers. Limit login attempts in nginx:

```nginx
# In the http block
limit_req_zone $binary_remote_addr zone=testportal_login:10m rate=10r/m;

# In the server block, next to the existing location for the app
location ~ ^/(accounts|admin)/login/ {
    limit_req zone=testportal_login burst=5 nodelay;
    proxy_pass http://<upstream>;   # same proxy settings as the main location
}
```

## After restarting

In a browser:

1. Load the suite list, a suite dashboard, a test case, a test plan and the bug verifications page while logged out. Each should load.
2. Log in, edit a result on a dashboard and save it. The cell and its tooltip should update.
3. Open **API token** in the sidebar and create a token.

From a terminal, using that token (`BASE=https://beta-testportal.aquaveo.com`):

```bash
# No token: expect 401
curl -s -o /dev/null -w '%{http_code}\n' -X POST "$BASE/api/suites/" -d name=deploy-check

# Wrong token: expect 401
curl -s -o /dev/null -w '%{http_code}\n' -X POST "$BASE/api/suites/" -d name=deploy-check \
  -H "Authorization: Token not-a-real-key"

# Your token: expect 201, then remove the check suite (expect 204)
curl -s -X POST "$BASE/api/suites/" -d name=deploy-check -H "Authorization: Token $TESTPORTAL_TOKEN"
curl -s -o /dev/null -w '%{http_code}\n' -X DELETE "$BASE/api/suites/<id from the line above>/" \
  -H "Authorization: Token $TESTPORTAL_TOKEN"

# A missing page shows a plain 404, not a debug page
curl -s "$BASE/no-such-page/" | head -5
```

## Local development

`DEBUG` is off unless you turn it on. For debug pages while developing:

```bash
export DEBUG=true
```

With `DEBUG` off locally, set `ALLOWED_HOSTS=localhost,127.0.0.1` and run `python manage.py collectstatic` first so static files are served.
