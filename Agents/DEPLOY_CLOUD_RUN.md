# Deploy TribunalHearing_01 to Cloud Run (gcloud)

From the **Agents** directory (same directory as `main.py` and `Dockerfile`). Run `gcloud run deploy` from inside `Agents/`.

## 1. Set environment variables

```bash
export GOOGLE_CLOUD_PROJECT="your-gcp-project-id"
export GOOGLE_CLOUD_LOCATION="us-central1"
export GOOGLE_GENAI_USE_VERTEXAI=True
```

If using an API key instead of Vertex AI:

```bash
export GOOGLE_GENAI_USE_VERTEXAI=False
export GOOGLE_API_KEY="your-api-key"
```

## 2. Deploy

```bash
gcloud run deploy tribunal-hearing-01 \
  --source . \
  --region $GOOGLE_CLOUD_LOCATION \
  --project $GOOGLE_CLOUD_PROJECT \
  --allow-unauthenticated \
  --set-env-vars="GOOGLE_CLOUD_PROJECT=$GOOGLE_CLOUD_PROJECT,GOOGLE_CLOUD_LOCATION=$GOOGLE_CLOUD_LOCATION,GOOGLE_GENAI_USE_VERTEXAI=$GOOGLE_GENAI_USE_VERTEXAI"
```

For authenticated-only access, omit `--allow-unauthenticated` and add your API key to env if needed:

```bash
gcloud run deploy tribunal-hearing-01 \
  --source . \
  --region $GOOGLE_CLOUD_LOCATION \
  --project $GOOGLE_CLOUD_PROJECT \
  --set-env-vars="GOOGLE_CLOUD_PROJECT=$GOOGLE_CLOUD_PROJECT,GOOGLE_CLOUD_LOCATION=$GOOGLE_CLOUD_LOCATION,GOOGLE_GENAI_USE_VERTEXAI=$GOOGLE_GENAI_USE_VERTEXAI,GOOGLE_API_KEY=$GOOGLE_API_KEY"
```

## 3. Prerequisites

- `gcloud` installed and logged in: `gcloud auth login` and `gcloud config set project $GOOGLE_CLOUD_PROJECT`
- Cloud Run and (if using Vertex AI) Vertex AI APIs enabled

After deployment, use the printed Service URL to open the ADK web UI or call the agent API (e.g. `/list-apps`, `/run_sse` with `app_name: "TribunalHearing_01"`).
