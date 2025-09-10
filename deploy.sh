#!/bin/bash

# Google Cloud Deployment Script for Customer Coach RAG Application
# This script deploys both backend and frontend to Google Cloud Run

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ID="nse-gcp-ema-tt-74522-sbx-1"
REGION="us-central1"
BACKEND_SERVICE="customer-coach-backend"
FRONTEND_SERVICE="customer-coach-frontend"

echo -e "${BLUE}🚀 Starting deployment of Customer Coach RAG Application...${NC}"

# Check if gcloud is installed and authenticated
if ! command -v gcloud &> /dev/null; then
    echo -e "${RED}�� Google Cloud CLI is not installed. Please install it first.${NC}"
    exit 1
fi

# Set the project
echo -e "${YELLOW}📋 Setting up Google Cloud project: ${PROJECT_ID}${NC}"
gcloud config set project $PROJECT_ID

# Enable required APIs
echo -e "${YELLOW}🔧 Enabling required Google Cloud APIs...${NC}"
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com
gcloud services enable aiplatform.googleapis.com
gcloud services enable storage.googleapis.com

# Build and deploy using Cloud Build
echo -e "${YELLOW}🏗️  Building and deploying with Cloud Build...${NC}"
gcloud builds submit --config cloudbuild.yaml .

# Get the deployed URLs
echo -e "${YELLOW}🔍 Getting deployed service URLs...${NC}"
BACKEND_URL=$(gcloud run services describe $BACKEND_SERVICE --region=$REGION --format='value(status.url)')
FRONTEND_URL=$(gcloud run services describe $FRONTEND_SERVICE --region=$REGION --format='value(status.url)')

# Update frontend environment with actual backend URL
echo -e "${YELLOW}🔄 Updating frontend configuration with backend URL...${NC}"
sed -i.bak "s|https://customer-coach-backend-PROJECT_ID.a.run.app|$BACKEND_URL|g" frontend/.env.production

# Rebuild and redeploy frontend with correct backend URL
echo -e "${YELLOW}🔄 Rebuilding frontend with correct backend URL...${NC}"
gcloud builds submit --config - . <<EOF
steps:
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/$PROJECT_ID/customer-coach-frontend:latest', './frontend']
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/$PROJECT_ID/customer-coach-frontend:latest']
  - name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
    entrypoint: 'gcloud'
    args:
      - 'run'
      - 'deploy'
      - '$FRONTEND_SERVICE'
      - '--image=gcr.io/$PROJECT_ID/customer-coach-frontend:latest'
      - '--region=$REGION'
      - '--platform=managed'
      - '--allow-unauthenticated'
      - '--port=80'
      - '--memory=512Mi'
      - '--set-env-vars=REACT_APP_API_BASE_URL=$BACKEND_URL/api/v1'
images:
  - 'gcr.io/$PROJECT_ID/customer-coach-frontend:latest'
EOF

# Final URL retrieval
FRONTEND_URL=$(gcloud run services describe $FRONTEND_SERVICE --region=$REGION --format='value(status.url)')

echo -e "${GREEN}✅ Deployment completed successfully!${NC}"
echo -e "${GREEN}📱 Frontend URL: ${FRONTEND_URL}${NC}"
echo -e "${GREEN}🔧 Backend API URL: ${BACKEND_URL}${NC}"
echo -e "${GREEN}📖 API Documentation: ${BACKEND_URL}/docs${NC}"
echo ""
echo -e "${BLUE}🎉 Your Customer Coach RAG application is now live and ready to share!${NC}"
echo -e "${BLUE}Share this link with others: ${FRONTEND_URL}${NC}"
