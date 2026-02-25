# Deploy Tribunal Hearing Web App to Google Cloud Run

This deploys the **Flask web application** (landing page, character selection, chat UI, TTS) to Cloud Run. The app calls your existing **Tribunal Hearing agent** (deployed separately) via its URL and uses **Google Cloud Text-to-Speech** for voice.

## Prerequisites

1. **Google Cloud project** with billing enabled.
2. **Agent already deployed** – The web app calls the agent at `AGENT_APP_URL`. If you haven’t deployed the agent yet, do that first (e.g. `gcloud run deploy tribunal-hearing-01 --source .` using the main Dockerfile and TribunalHearing_01).
3. **gcloud CLI** – [Install](https://cloud.google.com/sdk/docs/install) and log in:
   ```bash
   gcloud auth login
   gcloud config set project YOUR_PROJECT_ID
   ```
4. **APIs enabled** – Cloud Run API and (for TTS) Cloud Text-to-Speech API:
   ```bash
   gcloud services enable run.googleapis.com texttospeech.googleapis.com
   ```

## Environment variables (production)

| Variable | Required | Description |
|----------|----------|-------------|
| `AGENT_APP_URL` | Yes | URL of your deployed Tribunal Hearing agent (e.g. `https://tribunal-hearing-01-xxxxx.run.app`). |
| `SUPABASE_SERVICE_ROLE_KEY` | Yes | Supabase service role key (for updating participants when user clicks Start Simulation). Set via `--set-env-vars` or [Secret Manager](https://cloud.google.com/run/docs/configuring/services/secrets). |
| `AGENT_APP_NAME` | No | Default `TribunalHearing_01`. |
| `GOOGLE_CLOUD_PROJECT` | No | For TTS; Cloud Run often sets this automatically. |

On Cloud Run, the service account needs:
- **Cloud Run Invoker** (if the agent is on Cloud Run and you use IAP/auth).
- **Cloud Text-to-Speech User** (or a role that allows `cloudtts.synthesizeSpeech`) for TTS.

If the agent is **public** (`--allow-unauthenticated`), no extra auth is needed for the web app to call it.

## Deploy with gcloud (recommended)

From the **MedGemma** project root (same directory as `Dockerfile.webapp` and `webapp/`).

**Option A – Build with Docker, then deploy**

```bash
# Set your project and region
export PROJECT_ID=your-gcp-project-id
export REGION=asia-southeast1

# Optional: agent URL (if different from default in call_agent.py)
export AGENT_URL=https://tribunal-hearing-01-582312997189.asia-southeast1.run.app

# Configure Docker for Artifact Registry
gcloud auth configure-docker $REGION-docker.pkg.dev --quiet

# Build the webapp image (use Dockerfile.webapp, not the agent Dockerfile)
docker build -f Dockerfile.webapp -t $REGION-docker.pkg.dev/$PROJECT_ID/cloud-run-source-deploy/tribunal-webapp:latest .

# Set Supabase key (get from Supabase Dashboard → Project Settings → API → service_role)
export SUPABASE_KEY=your_supabase_service_role_key

# Push and deploy (replace the key with your actual value or use Secret Manager)
gcloud run deploy tribunal-webapp \
  --image $REGION-docker.pkg.dev/$PROJECT_ID/cloud-run-source-deploy/tribunal-webapp:latest \
  --region $REGION \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars "AGENT_APP_URL=$AGENT_URL,SUPABASE_SERVICE_ROLE_KEY=$SUPABASE_KEY"
```

If the Artifact Registry repo doesn’t exist yet, create it (or let the first push create it, depending on your project):

```bash
gcloud artifacts repositories create cloud-run-source-deploy \
  --repository-format=docker --location=$REGION \
  --description="Cloud Run source deploy" 2>/dev/null || true
```

**Option B – Cloud Build with custom Dockerfile**

Create a `cloudbuild.webapp.yaml` in the project root:

```yaml
steps:
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-f', 'Dockerfile.webapp', '-t', '${_IMAGE}', '.']
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', '${_IMAGE}']
images: ['${_IMAGE}']
```

Then run:

```bash
gcloud builds submit --config=cloudbuild.webapp.yaml \
  --substitutions=_IMAGE=$REGION-docker.pkg.dev/$PROJECT_ID/cloud-run-source-deploy/tribunal-webapp:latest .
gcloud run deploy tribunal-webapp --image $REGION-docker.pkg.dev/$PROJECT_ID/cloud-run-source-deploy/tribunal-webapp:latest ...
```

Note: `gcloud run deploy --source .` uses the root **Dockerfile** (agent), not **Dockerfile.webapp**, so use one of the options above for the web app.

## One-off: create Artifact Registry repo

If the first deploy fails with “repository not found”, create the repo:

```bash
gcloud artifacts repositories create cloud-run-source-deploy \
  --repository-format=docker --location=$REGION \
  --description="Cloud Run images"
```

## Deploy with Cloud Build (one command)

From the **MedGemma** project root:

```bash
export PROJECT_ID=your-gcp-project-id
export REGION=asia-southeast1

gcloud builds submit --config=cloudbuild.webapp.yaml .
```

Then set the Supabase key (not stored in the repo):

```bash
gcloud run services update tribunal-webapp --region $REGION \
  --set-env-vars "SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key"
```

Edit `cloudbuild.webapp.yaml` to set your `PROJECT_ID`, `REGION`, and `AGENT_APP_URL` before running the build.

## After deploy

- The command output will show the **Service URL** (e.g. `https://tribunal-webapp-xxxxx.run.app`). Open it in a browser to use the app.
- To add or change env vars later:
  ```bash
  gcloud run services update tribunal-webapp --region $REGION \
    --set-env-vars "AGENT_APP_URL=https://...,SUPABASE_SERVICE_ROLE_KEY=..."
  ```

## TTS (Gemini / Text-to-Speech)

The app uses **Google Cloud Text-to-Speech (v1beta1)** with the Gemini TTS model. On Cloud Run the default service account is used. Ensure:

1. **Cloud Text-to-Speech API** is enabled for the project.
2. The Cloud Run service account has permission to call the TTS API (e.g. **Cloud Text-to-Speech User** or a custom role with `cloudtts.synthesizeSpeech`).

If you use a **Vertex AI / Gemini** quota project, set `GOOGLE_CLOUD_PROJECT` (and optionally `GOOGLE_GENAI_USE_VERTEXAI`) as needed for your TTS setup.
