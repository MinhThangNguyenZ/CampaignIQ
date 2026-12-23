# Operating CampaignIQ

## Data boundaries

```mermaid
flowchart TD
    A[Public CSV] --> B[Checksum and header check]
    B --> C[Local assignment table]
    C --> D[Staging and reconciliation]
    D --> E[SQL summaries]
    B --> F[Experiment estimates]
    B --> G[Training assignments]
    B --> H[Held-out assignments]
    G --> I[Three classifiers]
    I --> J[Ranked holdout curves]
    H --> J
    J --> K[Aggregate JSON]
    E --> K
    F --> K
    K --> L[Read-only dashboard]
    M[Scenario assumptions] --> L
```

The app loads only [summary.json](../dashboard/summary.json). It cannot submit a mailing, update the warehouse or identify a customer. The report contains three campaign rows, 32 customer groups, six channel comparisons, four estimates and 42 points on the targeting curves. The approved columns are listed in [snapshot.py](../src/snapshot.py).

The original CSV, DuckDB database, generated dbt artifacts, profiles and private keys stay outside Git. The Docker build context allows only the app modules, aggregate report, styles, runtime requirements and public theme configuration.

## Checks and delivery

On a pull request or a push to main, [GitHub Actions](../.github/workflows/campaigniq.yml) installs isolated Python and dbt environments. It runs the local pipeline and notebook, checks that published aggregates can be regenerated, builds the Docker image and exercises the app inside it. Successful main builds package the dashboard and container definition as a downloadable artifact.

```sh
docker build -t campaigniq .
docker run --rm -p 127.0.0.1:8501:8501 campaigniq
```

The image runs as a non-root user. The process listens on the host-provided `PORT`, defaulting to 8501. The health check requests `/_stcore/health`. The container needs no database connection or secrets.

### Optional deployment

After the owner selects and approves a Docker host, connect it to this repository’s main branch and disable automatic releases on push. For a provider that supports an HTTPS POST deploy hook, store the hook as `DEPLOY_HOOK_URL` in the GitHub `production` environment. Use an environment reviewer and restrict deployments to main. Never put a hook URL in the repository or logs.

Run the **CampaignIQ** workflow manually on main and select **deploy** only for an approved release. The deployment job will request a build after verification succeeds. The hook confirms only that the host received the request. Verify the deployed revision and health endpoint, then open the four views. Use the host’s previous successful release to roll back if needed.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| CSV verification fails | Preserve the current file for inspection. Compare with the [published checksum](https://raw.githubusercontent.com/tensorflow/datasets/master/tensorflow_datasets/recommendation/hillstrom/checksums.tsv) and obtain a clean copy. |
| dbt adapter error | Use `.venv/bin/dbt` from the warehouse setup. The original macOS freeze contains a different dbt executable. |
| Snapshot mismatch | Compare the first differing table, review the SQL or model change and reproduce it before refreshing the report. |
| XGBoost cannot load OpenMP | Run the Make targets from the project root. If the bundled macOS library is absent, install the OpenMP runtime for your system. |
| Cloud upload fails | Check the approved role, warehouse and key configuration privately. The loader publishes the temporary upload only after verifying its row count. |

Local development used macOS system Python 3.9. The pinned dbt 1.10 line supports that setup but reports deprecation. Prefer Python 3.11 for a fresh build and review adapter upgrades before using a live cloud environment.

**Interview question** — If a new model changes the simulator, which checks would you run before replacing the dashboard’s aggregate report?
