# Telco Churn Prediction App

MSITM 6341 · Group A · Richard Hansel, Katy Huang, Angela Cortes

A web app for telecom retention teams. It predicts which customers are likely to leave, shows why, and suggests how to keep them.

React frontend → Flask REST API → scikit-learn model + AI suggestions.

## Installation

You need Python 3.10 or newer and Node.js 18 or newer.

Clone the repository:

```bash
git clone https://github.com/<org>/MSITM6341-Python-Group-A-Final.git
cd MSITM6341-Python-Group-A-Final
```

Create a virtual environment and install the backend:

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # macOS / Linux
pip install -r backend/requirements.txt
```

Train the model once. It saves `backend/models/churn_lr.joblib` and checks the results match the midterm:

```bash
python backend/ml/train.py
```

Install the frontend:

```bash
cd frontend
npm install
```

Add your AI key (optional). Copy `.env.example` to `.env` and paste a free key from https://console.groq.com into `AI_API_KEY`. Without a key the app still works and shows rule based suggestions. Never commit `.env`.

Verify the install:

```bash
pytest backend/tests
```

## Common commands

Run them from the repo root (frontend commands from `frontend/`).

| Task | Command |
|---|---|
| Train the model | `python backend/ml/train.py` |
| Run the API | `python backend/app.py` |
| Run the frontend | `npm run dev` |
| Run all tests | `pytest backend/tests` |
| Run one test file | `pytest backend/tests/test_api.py` |
| See every test name | `pytest backend/tests -v` |
| Add a backend package | add it to `backend/requirements.txt`, then `pip install -r backend/requirements.txt` |

The trained model is committed in `backend/models/`, so the app runs right after cloning. Run `train.py` again only after you change the scikit-learn version, because a model only loads reliably with the version that created it, and commit both files.

## Usage

Start the API, then the frontend, in two terminals:

```bash
python backend/app.py             # http://127.0.0.1:5000/api
cd frontend && npm run dev        # http://localhost:5173
```

The app has 2 screens:

| Screen | What it does |
|---|---|
| Dashboard | Total customers, churn rate, model results, churn by contract, customers by risk level |
| Customer | Enter a profile, click Predict churn risk, then Generate retention suggestions |

Risk levels: Low below 40%, Medium 40% to 70%, High above 70%.

### API

| Method and path | Returns |
|---|---|
| `GET /api/health` | `{"status": "ok", "model": "logistic_regression"}` |
| `GET /api/dashboard` | Total customers, churn rate, churn by contract, model results, customers by risk level |
| `POST /api/predict` | Probability, risk level and top 6 factors |
| `POST /api/suggestions` | 3 to 5 retention suggestions, `"source": "ai"` or `"rules"` |

Both POST endpoints take `{"customer": {...}}` with the 19 customer fields. Errors return `{"error": "<message>"}` with status 400.

To try the API by hand, open `backend/api_requests.http` in PyCharm or VS Code (REST Client) and click the arrow next to a request.

### AI suggestions

The default AI is the Groq free tier. To use another OpenAI compatible service, change `AI_BASE_URL` and `AI_MODEL` in `.env`:

| Service | AI_BASE_URL | Key |
|---|---|---|
| Groq (default) | `https://api.groq.com/openai/v1` | Free at console.groq.com |
| OpenRouter | `https://openrouter.ai/api/v1` | Free models end in `:free` |
| Ollama (local) | `http://localhost:11434/v1` | No key needed |

If the AI fails, times out, reaches its free limit, or returns bad JSON, the app shows rule based suggestions instead. The demo never breaks.

## Model

Logistic Regression (C = 0.01, balanced class weights), trained on the Kaggle Telco Customer Churn dataset (7,043 customers, 26.5% churn). Results on the 1,409 test customers:

| Accuracy | Precision | Recall | F1 | ROC AUC |
|---|---|---|---|---|
| 0.742 | 0.510 | 0.773 | 0.614 | 0.839 |

These match the midterm, and `train.py` checks it on every run.

## Architecture

Clean architecture with 4 layers:

```
backend/
  app.py         # creates the Flask app, loads the model once
  api/           # routes: read JSON, call a service, return JSON
  ml/            # data cleaning, features, training, predictions
  ai/            # AI suggestions and the rule based fallback
  domain/        # customer, prediction and suggestion objects, pure Python
  tests/         # pytest, mirrors the folders above
  models/        # trained model, created by train.py and committed
frontend/        # React (Vite) app
data/            # Kaggle CSV
```

Dependencies point inward: `api` → `ml` and `ai` → `domain`. The domain imports no Flask, no scikit-learn and no AI client.

Details for each module, the JSON shapes and the design decisions are in [backend/README_ML_AI.md](backend/README_ML_AI.md).

## Deploy to Vercel

The app deploys as **two Vercel projects** from this same repository: one for the API and one for the React app. Both use the free Hobby plan.

### 1. Backend (Flask API)

1. At [vercel.com/new](https://vercel.com/new), import this repository.
2. Set **Root Directory** to `backend`. Vercel reads `backend/vercel.json`, which runs the app from `backend/wsgi.py`.
3. Add these **Environment Variables**:

| Name | Value |
|---|---|
| `AI_API_KEY` | Your Groq key (optional: without it the app uses rule based suggestions) |
| `AI_BASE_URL` | `https://api.groq.com/openai/v1` |
| `AI_MODEL` | `openai/gpt-oss-120b` |
| `CORS_ORIGINS` | The frontend address from step 2, for example `https://telco-churn.vercel.app` |

4. Deploy, then open `https://<backend>.vercel.app/api/health`. It should answer `{"status": "ok"}`.

The trained model in `backend/models/` is committed, so Vercel does not train anything. If you change the scikit-learn version in `requirements.txt`, run `python backend/ml/train.py` again and commit both model files.

### 2. Frontend (React)

1. Import the same repository again as a second project.
2. Set **Root Directory** to `frontend`. Vercel detects Vite automatically.
3. Add the Environment Variable `VITE_API_BASE_URL` = `https://<backend>.vercel.app/api`.
4. Deploy, then go back to the backend project, put the frontend address in `CORS_ORIGINS`, and redeploy the backend.

### Good to know

- **First request is slow.** After a few idle minutes the API needs a few seconds to load pandas and scikit-learn. Open the app a minute before a demo.
- **Size.** The Python packages take about 350 MB, under Vercel's 500 MB limit for Python functions.
- **Changing an Environment Variable needs a redeploy** to take effect.
- **Never put a key in the code.** Keys go only in the Vercel dashboard or your local `.env`.

## Team workflow

1. One GitHub issue per task. Assign yourself before you start.
2. One branch per task, for example `feature/predict-api`.
3. Small commits with clear messages.
4. Pull request into `main` with `Closes #<issue>`. A teammate reviews before merge.
5. Talk in the Teams channel, not in private chat.

## Security

Keys go only in `.env`, which is git ignored. Never paste a key into a commit, an issue or a chat. If a key leaks, delete it in the provider's console and create a new one.
