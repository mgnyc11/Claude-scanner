#!/bin/bash
# =============================================================================
# Stock Scanner - Google Cloud Run Deployment Script
# =============================================================================
# Run this once to set up everything, then use 'gcloud run deploy' for updates.
#
# Prerequisites:
#   1. Google Cloud SDK (gcloud) installed: https://cloud.google.com/sdk/install
#   2. A GCP project created
#   3. Your Tiingo API key
#
# Usage:
#   chmod +x deploy.sh
#   ./deploy.sh
# =============================================================================

set -e

# ---- Configuration (edit these) ----
PROJECT_ID="${GCP_PROJECT_ID:-}"
REGION="us-east1"
SERVICE_NAME="stock-scanner"
GCS_BUCKET="${GCS_BUCKET:-${PROJECT_ID}-scanner-data}"
TIINGO_API_KEY="${TIINGO_API_KEY:-}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}Stock Scanner - Cloud Run Deployment${NC}"
echo "================================================"

# ---- Validate inputs ----
if [ -z "$PROJECT_ID" ]; then
    echo -e "${YELLOW}Enter your GCP Project ID:${NC}"
    read -r PROJECT_ID
fi

if [ -z "$TIINGO_API_KEY" ]; then
    echo -e "${YELLOW}Enter your Tiingo API key:${NC}"
    read -r TIINGO_API_KEY
fi

echo ""
echo "Project:    $PROJECT_ID"
echo "Region:     $REGION"
echo "Service:    $SERVICE_NAME"
echo "GCS Bucket: $GCS_BUCKET"
echo ""
echo -e "${YELLOW}Proceed? (y/n)${NC}"
read -r CONFIRM
if [ "$CONFIRM" != "y" ]; then
    echo "Aborted."
    exit 0
fi

# ---- Set project ----
echo -e "\n${GREEN}[1/7] Setting GCP project...${NC}"
gcloud config set project "$PROJECT_ID"

# ---- Enable required APIs ----
echo -e "\n${GREEN}[2/7] Enabling required APIs...${NC}"
gcloud services enable \
    cloudbuild.googleapis.com \
    run.googleapis.com \
    storage.googleapis.com \
    cloudscheduler.googleapis.com

# ---- Create GCS bucket ----
echo -e "\n${GREEN}[3/7] Creating GCS bucket...${NC}"
if gsutil ls -b "gs://$GCS_BUCKET" 2>/dev/null; then
    echo "Bucket gs://$GCS_BUCKET already exists"
else
    gsutil mb -l "$REGION" "gs://$GCS_BUCKET"
    echo "Created gs://$GCS_BUCKET"
fi

# ---- Build and deploy ----
echo -e "\n${GREEN}[4/7] Building Docker image...${NC}"
gcloud builds submit \
    --tag "gcr.io/$PROJECT_ID/$SERVICE_NAME" \
    .

echo -e "\n${GREEN}[5/7] Deploying to Cloud Run...${NC}"
gcloud run deploy "$SERVICE_NAME" \
    --image "gcr.io/$PROJECT_ID/$SERVICE_NAME" \
    --region "$REGION" \
    --platform managed \
    --allow-unauthenticated \
    --memory 2Gi \
    --timeout 900 \
    --set-env-vars "DEPLOY_ENV=cloud,GCS_BUCKET=$GCS_BUCKET,TIINGO_API_KEY=$TIINGO_API_KEY"

# ---- Get the service URL ----
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
    --region "$REGION" \
    --format "value(status.url)")

echo -e "\n${GREEN}[6/7] Service deployed at: ${NC}$SERVICE_URL"

# ---- Create Cloud Scheduler job for daily 8 AM ET scan ----
echo -e "\n${GREEN}[7/7] Setting up daily scan schedule (8:00 AM ET)...${NC}"

# Delete existing job if present
gcloud scheduler jobs delete "daily-stock-scan" \
    --location "$REGION" \
    --quiet 2>/dev/null || true

gcloud scheduler jobs create http "daily-stock-scan" \
    --location "$REGION" \
    --schedule "0 8 * * 1-5" \
    --time-zone "America/New_York" \
    --uri "${SERVICE_URL}/api/scan/run" \
    --http-method POST \
    --description "Daily stock scanner - 8 AM ET weekdays"

echo ""
echo "================================================"
echo -e "${GREEN}Deployment complete!${NC}"
echo ""
echo "Dashboard:  $SERVICE_URL"
echo "API:        $SERVICE_URL/api/scan/results"
echo "Health:     $SERVICE_URL/api/health"
echo ""
echo "The scanner runs automatically at 8:00 AM ET, Mon-Fri."
echo "To trigger manually: curl -X POST $SERVICE_URL/api/scan/run"
echo "================================================"
