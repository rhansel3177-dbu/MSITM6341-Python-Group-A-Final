# Backend: ML pipeline, AI suggestions and REST API

This backend turns a customer profile into a churn probability, a risk level, the top factors, and 3 to 5 retention suggestions, served by a Flask REST API.

## Quick start

From the repo root:

```bash
pip install -r backend/requirements.txt
python backend/ml/train.py        # trains once, saves backend/models/
pytest backend/tests              # 123 tests, no internet needed
python backend/app.py             # API at http://127.0.0.1:5000/api
```

To try the API by hand, open `backend/api_requests.http` in PyCharm (or VS Code with REST Client) and click the green arrow next to each request.

`train.py` prints the test results and checks that they match the midterm:

| Metric | Final pipeline | Midterm |
|---|---|---|
| Accuracy | 0.742 | 0.742 |
| Precision | 0.510 | 0.510 |
| Recall | 0.773 | 0.773 |
| F1 | 0.614 | 0.614 |
| ROC AUC | 0.839 | 0.839 |

The trained model files are committed, because the deployed API loads them. Run `train.py` again if you change the scikit-learn version, then commit both files.

## AI settings

Copy `.env.example` to `.env` at the repo root and add your own free Groq key from https://console.groq.com. Each person uses their own key, so nobody shares a secret and each key has its own free limit.

Without a key, or when the AI fails, times out, hits a limit, or returns bad JSON, the app returns rule based suggestions with `"source": "rules"`. The app never breaks because of the AI.

To use OpenRouter or a local Ollama, change `AI_BASE_URL` and `AI_MODEL` in `.env`. No code change is needed.

### Keeping the AI consistent with the model

In testing, the AI suggested "Switch to paperless billing" to a low risk customer with paperless billing = No. In our model that change raises the risk. The AI used general knowledge instead of our data. Three layers now prevent this:

1. **What if table.** For `/api/suggestions`, `ChurnPredictor.predict(profile, include_guide=True)` predicts the customer again with every value of every field the team can change (contract, payment, billing, services). The result, a `ValueGuide`, tells which changes lower the risk and which raise it, for this exact customer. It takes about 20 ms.
2. **Prompt rules.** The prompt sends that table and explains that "lowers" factors protect the customer and must not change, that only changes that lower the risk may be suggested, and what to suggest at each risk level. For low risk customers: relationship actions only (loyalty reward, thank you note, check in call).
3. **Safety check.** The AI must say which field and value each suggestion changes (`change_field`, `change_to`). `ai/guardrails.py` removes any suggestion that would raise the risk. If fewer than 3 remain, the rule based suggestions are used. These two fields stay in the backend: the frontend still receives the same 4 fields.

The model itself did not change.

## Folder structure

```
backend/
├── app.py               create_app(): config, CORS, error handlers, /api/health
├── api/                 Flask Blueprints (thin routes: read JSON, call a service, return JSON)
│   ├── churn_routes.py  POST /api/predict, POST /api/suggestions
│   └── errors.py        ApiError + JSON responses for every error
├── api_requests.http    manual API tests for PyCharm or VS Code
├── domain/              plain Python objects, no Flask, no scikit-learn
│   ├── customer.py      CustomerProfile + ValidationError (the 19 input fields)
│   ├── prediction.py    RiskLevel, Factor, PredictionResult, ValueGuide (what if results)
│   └── suggestion.py    Suggestion, SuggestionResult
├── ml/
│   ├── config.py        paths, columns, C = 0.01, midterm metrics
│   ├── data.py          TelcoDataLoader (reads and checks the CSV) + split_features_target
│   ├── cleaning.py      TelcoDataCleaner + CleaningReport (the midterm cleaning steps)
│   ├── features.py      FeatureEngineer (NumServices, AvgMonthlySpend, TenureGroup)
│   ├── pipeline.py      build_pipeline(): features, encoding + scaling, Logistic Regression
│   ├── train.py         trains, evaluates, saves the model and metadata
│   └── predict.py       ChurnPredictor + FactorExplainer
├── ai/
│   ├── base.py          SuggestionProvider interface
│   ├── prompt.py        PromptBuilder (with the what if table) + ResponseParser
│   ├── guardrails.py    removes AI suggestions that would raise the risk
│   ├── providers.py     OpenAICompatibleProvider (Groq, OpenRouter, Ollama)
│   ├── rules.py         RuleBasedProvider (fallback)
│   └── suggestions.py   RetentionAdvisor: AI first, rules if anything fails
└── tests/
```

Dependencies only point inward: `api` uses `ml`, `ai` and `domain`. `ai` and `ml` use `domain`, and `domain` uses nothing.

## The API

`app.py` uses the app factory pattern. `create_app()` loads the model and the AI advisor once, sets CORS, registers the JSON error handlers and the Blueprints, and returns the app. Tests call `create_app(predictor=..., advisor=...)` with their own objects, so they never need the real model files or an AI key.

| Endpoint | Returns |
|---|---|
| `GET /api/health` | `{"status": "ok", "model": "logistic_regression"}` |
| `GET /api/dashboard` | dataset and model numbers for the Dashboard (see below) |
| `POST /api/predict` | probability, risk level, top factors |
| `POST /api/suggestions` | `{"source": "ai" or "rules", "suggestions": [...]}` |

Every error returns `{"error": "<message>"}`: 400 for invalid input or a body that is not JSON, 404 for an unknown route, 405 for a wrong method, 413 for a body over 16 KB, 500 for anything unexpected (the details go to the server log, never to the browser).

CORS allows only the Vite dev server (`http://localhost:5173`) by default. Change `CORS_ORIGINS` in `.env` to allow more.

### Adding a new endpoint (for example /api/dashboard)

1. Create `backend/api/dashboard_routes.py` with `dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api")`.
2. Add the route with `@dashboard_bp.get("/dashboard")`. Raise `ApiError("message", status)` for errors.
3. Register it in `create_app()` with `app.register_blueprint(dashboard_bp)`.
4. Add tests in `backend/tests/` with the `client` fixture pattern from `test_api.py`.

### Validation

`CustomerProfile.from_dict` covers the validation checklist: missing fields, unknown categories such as Contract "Three year", text or negative numbers, SeniorCitizen as 0/1, "No internet service" mapped to "No", and a blank TotalCharges as $0 when tenure is 0. It reports all problems in one message.

`/api/suggestions` predicts again on the server instead of trusting the prediction the browser sends. It takes a few milliseconds, and the Suggestions button then works even before Predict.

### For the Dashboard

`backend/models/churn_lr_metadata.json` (created by `train.py`) has everything about the model:

- `dataset_summary`: total customers, churned, churn rate, churn by contract
- `test_metrics`: accuracy, precision, recall, F1, ROC AUC
- `test_risk_counts`: Low, Medium, High counts on the 1,409 test customers
- `confusion_matrix`
- `input_schema.categories`: allowed values for every form dropdown

### Dashboard response (Katy)

`GET /api/dashboard` takes no body. `train.py` saves the dataset numbers in `churn_lr_metadata.json`, and `ml/dashboard.py` builds this response from it once at startup. The API never reads the CSV. Run `train.py` again after pulling this change:

```json
{
  "total_customers": 7043, "churned": 1869, "churn_rate": 0.2654,
  "churn_by_contract": [
    {"contract": "Month-to-month", "rate": 0.4271},
    {"contract": "One year", "rate": 0.1127},
    {"contract": "Two year", "rate": 0.0283}
  ],
  "model": {"name": "Logistic Regression", "accuracy": 0.7424, "recall": 0.7727,
            "churners_caught": 289, "churners_total": 374, "test_size": 1409},
  "risk_counts": {"Low": 704, "Medium": 402, "High": 303},
  "risk_cutoffs": {"medium": 0.4, "high": 0.7}
}
```

Rates are fractions between 0 and 1. `risk_counts` are for the 1,409 test customers.

## Request and response (Katy)

`POST /api/predict` and `POST /api/suggestions` both take `{"customer": {...}}` with the 19 fields:

```json
{
  "customer": {
    "customerID": "4821-KLMZQ",
    "gender": "Female", "SeniorCitizen": "No", "Partner": "No", "Dependents": "No",
    "tenure": 3, "PhoneService": "Yes", "MultipleLines": "No",
    "InternetService": "Fiber optic", "OnlineSecurity": "No", "OnlineBackup": "No",
    "DeviceProtection": "No", "TechSupport": "No", "StreamingTV": "No",
    "StreamingMovies": "No", "Contract": "Month-to-month", "PaperlessBilling": "Yes",
    "PaymentMethod": "Electronic check", "MonthlyCharges": 89.5, "TotalCharges": 268.5
  }
}
```

The `/api/predict` response for this customer:

```json
{
  "probability": 0.8992,
  "risk_level": "High",
  "model": "logistic_regression",
  "top_factors": [
    {"feature": "Tenure: 3 months", "direction": "raises", "impact": 0.763},
    {"feature": "Monthly charges: $89.50", "direction": "raises", "impact": 0.265},
    {"feature": "Payment: Electronic check", "direction": "raises", "impact": 0.259},
    {"feature": "Average monthly spend: $89.50", "direction": "raises", "impact": 0.253},
    {"feature": "Number of services: 1", "direction": "raises", "impact": 0.252},
    {"feature": "Internet: Fiber optic", "direction": "raises", "impact": 0.25}
  ]
}
```

The `/api/suggestions` response:

```json
{
  "source": "ai",
  "suggestions": [
    {"priority": "High", "type": "Discount", "title": "Offer a discount on a one year contract",
     "reason": "Month-to-month contract is a top risk factor."}
  ]
}
```

`type` is one of Discount, Contract, Support, Billing, Engagement, Service. `priority` is High, Medium or Low.

## Design decisions

1. **One saved Pipeline.** The encoder, scaler and model are saved together, so Flask sends the raw form values and never encodes anything by hand.
2. **Engineered features inside the pipeline.** NumServices, AvgMonthlySpend and TenureGroup are built by `FeatureEngineer`, not in React or Flask.
3. **Factors compared with the average customer.** `impact` is `coefficient x (customer value - average value)`, added up per original column. A plain coefficient x value would never show Month-to-month, because it is the dropped dummy column.
4. **Midterm logic, rebuilt as classes.** The midterm Task 2.1 script was rewritten as `TelcoDataCleaner` (cleaning) and `FeatureEngineer` (features), with the same decisions documented in their docstrings. Before removing the old script, we checked that the new code gives identical cleaned data, identical features, and the same probabilities on all 1,409 test customers. The tests keep checking the midterm numbers: 11 blank totals, 9,156 "No internet service" values, the confusion matrix and the five metrics.
5. **AI behind an interface.** Any provider that follows `SuggestionProvider` can replace another. The rules are one such provider.
