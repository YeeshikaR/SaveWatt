# SaveWatt Frontend

SaveWatt is a React + Vite app for reviewing electricity bills, estimating appliance use, and acting on personalized winter energy recommendations.

## Run locally

Requires Node.js 22.12 or newer.

```powershell
cd frontend
npm install
npm run dev
```

Without `VITE_API_URL`, the app uses clearly labeled illustrative demo responses. To connect FastAPI, create `.env.local` from `.env.example` and set the backend origin:

```env
VITE_API_URL=http://localhost:8000
```

Restart Vite after changing environment variables. The FastAPI service must allow the frontend origin (`http://localhost:5173`) through CORS. SaveWatt calls `GET /api/health` on startup and shows whether the configured API is connected.

## Backend endpoints

`src/services/api.js` is the integration boundary and implements the agreed contract:

- `POST /api/bills/upload` with multipart field `file`
- `POST /api/appliances` with `{ "appliances": [...] }`
- `POST /api/analyze` with verified bill units, amount, tariff, and appliances
- `POST /api/recommendations` with the analysis request payload
- `POST /api/simulate` with bill fields and appliances
- `GET /api/history`
- `GET /api/health`

Bill extraction fields remain editable. The user must confirm them before analysis runs. Bill units are labeled as actual meter values; appliance consumption is separately labeled estimated. Estimated savings are only rendered from the API response. Demo values and demo savings are explicitly illustrative.

The simulator sends both `hours` (the updated daily hours) and `original_hours` so the backend can calculate the cost change.

## Build and deploy

```powershell
npm run lint
npm run build
```

For Vercel, set the project root to `frontend`, use `npm run build` as the build command, and `dist` as the output directory. Set `VITE_API_URL` in the Vercel project environment variables to the deployed FastAPI origin. Configure the backend CORS allowlist to include the deployed frontend domain.