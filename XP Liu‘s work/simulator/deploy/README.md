# Containerized automatic deployment

The NAS runs two dedicated Docker containers:

- `ece445-simulator`: the public app, non-root, read-only filesystem, no NAS mounts or Docker access.
- `ece445-updater`: checks GitHub's `UILPX` branch every 60 seconds and manages simulator releases. Git, SSH, Python and Docker CLI dependencies live in its image. No host Python service or cron job is installed.

Changes must be **pushed** to GitHub. A local commit alone is invisible to the NAS. Only changes to the `simulator/` tree trigger a deployment. Multiple pushes between checks are coalesced into the latest branch revision.

The updater fetches using a dedicated read-only repository deploy key, extracts `simulator/` to an immutable commit directory, builds a tagged image, and runs the Python regression suite in a disposable container without network access. It switches the app only after tests pass, waits for health, and restores the previous image/configuration if the switch fails. Failed commits are not repeatedly rebuilt; push a fix or run a manual retry. Updating restarts the app and resets visitors' in-memory simulations. Existing releases/images remain available for rollback and require periodic disk-space review.

## Installation layout

```text
/vol2/1000/docker/ece445-simulator/
  compose.yaml                 initial deployment / bootstrap rollback
  DEPLOYED_COMMIT
  updater/                     installed copy of this directory
  source.git/                  shallow Git checkout storage
  releases/<commit>/           extracted simulator snapshots
  auto-update-state.json       current, previous, failure and check status
  auto-update.log               rotating deployment log
/vol2/1000/docker/ece445-deployment-credentials/
  id_ed25519                   repository-specific read-only private key
  id_ed25519.pub
  known_hosts                  github.com keys obtained from GitHub HTTPS metadata
```

Keep credentials outside Git. Register only the public key through GitHub's [deploy keys API](https://docs.github.com/en/rest/deploy-keys/deploy-keys), with `read_only: true`. Obtain server host keys from the authenticated HTTPS [metadata endpoint](https://docs.github.com/en/rest/meta/meta); SSH host-key checking stays enabled.

The updater mounts the deployment directory at the same absolute path on host and container because Docker test bind mounts are resolved by the host daemon. Its Docker socket mount grants host-level Docker management authority; this is a trusted deployment controller, **not a security sandbox for untrusted code**. It exposes no ports and never serves visitor requests. `DAC_OVERRIDE` accommodates fnOS ACL-based shared-directory permissions. The public app receives neither this capability nor these mounts. Only trusted changes should be pushed to the deployed branch.

Install this directory as `updater/`, then:

```sh
docker compose -p ece445-deployment -f /vol2/1000/docker/ece445-simulator/updater/compose.yaml up -d --build
```

The original app/network must already exist. Its explicit `172.31.241.0/28` network avoids the NAS ZeroTier route. The updater joins that network to check app health; the public app still publishes only `127.0.0.1:19445` for Cloudflare Tunnel.

## Operations

```sh
cat /vol2/1000/docker/ece445-simulator/auto-update-state.json
tail -50 /vol2/1000/docker/ece445-simulator/auto-update.log
docker ps --filter name=ece445
```

Pause automatic deployments without stopping the website:

```sh
docker stop ece445-updater
```

Resume with `docker start ece445-updater`. To explicitly retry a failed commit, stop the updater, then run:

```sh
docker compose -p ece445-deployment -f /vol2/1000/docker/ece445-simulator/updater/compose.yaml run --rm updater --root /vol2/1000/docker/ece445-simulator --retry
docker start ece445-updater
```

The deployed controller does not automatically replace its own image. Changes to `deploy/` are versioned and tested, but installing controller changes requires copying the reviewed files into `updater/` and rebuilding that service. This keeps the rollback manager independent of candidate app releases.
