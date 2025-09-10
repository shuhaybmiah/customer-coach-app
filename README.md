# Customer Coach Application

A RAG-powered Customer Coach for telecommunications insights with a React frontend and FastAPI backend.

## Deployment Information

This application is deployed in two parts:

### Frontend
- Deployed on GitHub Pages: https://shuhaybmiah.github.io/customer-coach-app
- Automatically deploys from the main branch using GitHub Actions

### Backend
- Deployed on Render.com: https://customer-coach-api.onrender.com
- Automatically deploys from the main branch

## Local Development

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm start
```

## Deployment Instructions

### Frontend Deployment
The frontend is automatically deployed to GitHub Pages when changes are pushed to the main branch, thanks to the GitHub Actions workflow in `.github/workflows/deploy.yml`.

### Backend Deployment
The backend is deployed to Render.com. Connect your GitHub repository to Render.com and it will automatically deploy using the configuration in `backend/render.yaml`.
