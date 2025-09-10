# Customer Coach Application

A RAG-powered Customer Coach for telecommunications insights with a React frontend and FastAPI backend.

## Deployment Information

This application is deployed as a unified solution on Render.com:

- **Application URL**: https://customer-coach-app.onrender.com
- Both frontend and backend are automatically deployed from the main branch
- No authentication required to access the application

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

The entire application (frontend and backend) is deployed to Render.com using the configuration in `render.yaml` at the project root.

To deploy your own copy:
1. Fork this repository to your GitHub account
2. Sign up for a free account at [Render.com](https://render.com)
3. Connect your GitHub account to Render
4. Create a new "Blueprint" instance and select your forked repository
5. Render will automatically detect the `render.yaml` file and set up both services
6. Once deployed, you'll have a single URL for the frontend that automatically connects to the backend
