# stride-lab

**My Garmin data, on my own hardware.** A self-hosted fitness dashboard that pulls activities, sleep, HRV and body metrics from the official Garmin Personal API into Postgres. It runs on a single-node Kubernetes homelab (k3s) managed with Flux.

![python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![postgres](https://img.shields.io/badge/postgres-17-4169E1?logo=postgresql&logoColor=white)
![k3s](https://img.shields.io/badge/k3s-single--node-FFC61C?logo=k3s&logoColor=black)
![flux](https://img.shields.io/badge/GitOps-Flux-5468FF?logo=flux&logoColor=white)
![license](https://img.shields.io/badge/license-MIT-green)

## Why

Garmin Connect shows you charts, but you can't query them. I wanted the raw data in SQL so I could ask my own questions, like whether my HRV actually tracks training load. I also wanted a real workload to learn Kubernetes on, rather than another hello-world.

## How it works

```mermaid
flowchart LR
  G[Garmin Personal API] -->|bearer token| I[ingester - Python CronJob]
  I -->|INSERT ... ON CONFLICT| P[(Postgres - raw JSONB)]
  P -->|SQL views| D[dashboard]
  R[homelab-gitops] -->|Flux reconcile| K[k3s on an old laptop]
  K --- I & P & D
```

- **Extract and load:** the ingester fetches JSON and upserts it as-is (`payload JSONB`, keyed on Garmin's IDs). Re-runs are idempotent, and a backfill is the same code with an older start date.
- **Transform in SQL:** pace, weekly load and sleep trends are Postgres views, so a new metric doesn't need a redeploy.
- **Secrets:** the API key is a SOPS + age encrypted Secret, safe in a public repo.

## Status

- [x] Pull JSON from the Garmin Personal API
- [ ] Raw Postgres schema + upserts
- [ ] HDD-backed storage, CloudNativePG
- [ ] Image to GHCR, CronJob + backfill Job
- [ ] Dashboard
- [ ] Strava, backups, alerts

## Run it locally

```bash
docker run -d --name pg -e POSTGRES_PASSWORD=dev -p 5432:5432 postgres:17
export GARMIN_API_KEY=...
export DATABASE_URL=postgresql://postgres:dev@localhost:5432/postgres
uv run python -m ingester
```

## Layout

```
ingester/    fetch + load
migrations/  SQL schema and views
web/         dashboard (soon)
```

Deployment manifests live in [homelab-gitops](https://github.com/codecalligrapher/homelab-gitops).

## License

MIT
