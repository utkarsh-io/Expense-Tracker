# Expense Tracker API

FastAPI backend for the Expense Tracker project.

## Initial setup

Run these commands from the `backend` directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Copy `.env.example` to `.env` and replace the placeholder database URLs with
the direct and pooled connection strings from Neon.

## Run the API

```powershell
fastapi dev
```

Then open:

- Health check: <http://127.0.0.1:8000/health>
- Database readiness: <http://127.0.0.1:8000/health/ready>
- Interactive API docs: <http://127.0.0.1:8000/docs>

The React development origin defaults to `http://localhost:5173`. Configure
additional comma-separated browser origins with `CORS_ALLOWED_ORIGINS`.

## Database migrations

Use the direct Neon connection configured as `DATABASE_URL`:

```powershell
alembic current
alembic upgrade head
```

## Verify the project

```powershell
pytest
ruff check .
ruff format --check .
```

Database integration tests use a transaction that is rolled back when the test
finishes. Run them explicitly against the configured development database:

```powershell
$env:RUN_DATABASE_TESTS = "1"
pytest tests/integration
Remove-Item Env:RUN_DATABASE_TESTS
```

## Authentication API

The initial authentication flow exposes:

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /users/me`

## User profile API

- `GET /users/me`
- `PATCH /users/me`
- `PUT /users/me/avatar`
- `DELETE /users/me/avatar`

Names are normalized and responses include initials derived from the first and
last words. Avatars accept decodable JPEG, PNG, or WebP files up to 5 MB and
dimensions up to 4096 by 4096 pixels. They are
stored under user-specific keys in the private Neon `uploads` bucket. Responses
contain a short-lived signed avatar URL when a custom avatar exists.

## Groups API

Authenticated users can create and read their groups:

- `POST /groups`
- `GET /groups`
- `GET /groups/{group_id}`
- `PATCH /groups/{group_id}`

Groups support an optional description and a predefined `icon_key`. Only the
active group owner can update this metadata.

## Group invitation API

Group owners can create and revoke reusable invitation links. Signed-in users
can join through a valid, unexpired link:

- `POST /groups/{group_id}/invites`
- `DELETE /groups/{group_id}/invites/{invite_id}`
- `GET /invites/{token}`
- `POST /invites/{token}/join`

## Group membership API

- `POST /groups/{group_id}/leave`
- `DELETE /groups/{group_id}/members/{user_id}`
- `PATCH /groups/{group_id}/members/{user_id}/role`

Members can leave voluntarily. Owners can remove active members or transfer
ownership to another active member. An owner must transfer ownership before
leaving the group.

### Expenses

- `POST /groups/{group_id}/expenses`
- `GET /expense-categories`
- `GET /groups/{group_id}/expenses?limit=50&offset=0&search=taxi&category=transport`
- `GET /groups/{group_id}/expenses/{expense_id}`
- `PATCH /groups/{group_id}/expenses/{expense_id}`
- `DELETE /groups/{group_id}/expenses/{expense_id}`

Expense creation supports `equal`, `exact`, `percentage`, and `shares` split
types. Percentages support two decimal places and must total 100. Share splits
use positive integer weights. All payers and split participants must have active
accounts in the group. Amounts are integer minor units, such as paise for INR or
cents for USD.

Every expense has a predefined category and a frontend icon key. Expense lists
support case-insensitive search by description or category with `search`, and an
exact category filter with `category`. Both query parameters can be combined.

### Group dashboard summary

- `GET /groups/{group_id}/summary`

The summary contains total expense count and amount, active member count, the
current user's paid amount, share and settlement-adjusted net balance, plus
expense totals grouped by category. Individual expense rows remain available
through the paginated expenses endpoint.

Group member and balance responses include avatar initials and short-lived
signed avatar URLs so participant images can be rendered without exposing the
private object-storage bucket.

### Balances

- `GET /groups/{group_id}/balances`

Each member's net balance is expense payments minus expense shares, plus
settlements sent and minus settlements received. A positive balance means the
member should receive money; a negative balance means they owe money. Former
members remain visible while their historical expenses exist.

### Settlement suggestions

- `GET /groups/{group_id}/settlement-suggestions`

Suggestions deterministically match debtors with creditors and do not change
balances.

### Recorded settlements

- `POST /groups/{group_id}/settlements`
- `GET /groups/{group_id}/settlements`
- `DELETE /groups/{group_id}/settlements/{settlement_id}`

Recorded payments reduce outstanding balances. A payment must follow the current
debt direction and cannot exceed the payer's debt or the receiver's credit.

### Income

Group income uses the same `POST /groups/{group_id}/expenses` endpoint and split formats as an
expense. Send `"transaction_type": "income"`; `paid_by_user_id` identifies the member who
received the money for the group. Income reverses the normal expense balance direction and is
reported separately in group summaries. Omitting `transaction_type` continues to create a normal
expense for backward compatibility.

### Recurring expenses and income

- `POST /groups/{group_id}/recurring-transactions`
- `GET /groups/{group_id}/recurring-transactions`
- `PATCH /groups/{group_id}/recurring-transactions/{rule_id}` to pause or resume
- `DELETE /groups/{group_id}/recurring-transactions/{rule_id}` to archive the schedule
- `POST /groups/{group_id}/recurring-transactions/process-due`

A schedule stores its amount, payer or receiver, category, split, start date, optional end date,
and a daily, weekly, monthly, or yearly interval. Due occurrences are processed before the group
screen loads and when the expense ledger is requested. Generated transactions are unique by
schedule and occurrence date, so retries cannot create duplicates. Archiving a schedule preserves
all transactions it already generated. If a referenced member leaves the group, generation pauses
until the schedule can be reviewed.

# AI expense entry

Natural-language expense parsing uses the Gemini Developer API. Create an API key in
[Google AI Studio](https://aistudio.google.com/apikey), then add it to `backend/.env`:

```env
GEMINI_API_KEY=your-api-key
GEMINI_MODEL=gemini-3.5-flash-lite
AI_EXPENSE_PARSING_ENABLED=true
AI_AUDIO_MAX_BYTES=5242880
```

Restart FastAPI after changing the environment. The frontend's **Add with AI** panel sends the
description to `POST /groups/{group_id}/expenses/ai/parse`. This endpoint returns an editable
draft and never creates an expense. The expense is saved only after the user reviews the form
and submits it through the normal expense API.

The same panel supports push-to-talk voice entry. The browser records a clip of up to 60 seconds
and sends it to `POST /groups/{group_id}/expenses/ai/parse-audio` as multipart form data under the
`audio` field. WebM, OGG, MP4/M4A, MP3, and WAV are accepted. Audio is held only for the request,
sent to Gemini for transcription and extraction, and is not stored. The default upload limit is
5 MB and can be changed with `AI_AUDIO_MAX_BYTES` up to 20 MB.

## Transaction images

Expenses, income, and recorded repayments support up to five JPEG, PNG, or WebP attachments,
each up to 10 MB. Files are stored privately in the existing Neon `uploads` bucket under unique
`transactions/` keys. Postgres stores only object metadata and the related transaction ID; read
APIs return short-lived signed URLs after checking active group membership.

- `GET /groups/{group_id}/expenses/{expense_id}/attachments`
- `POST /groups/{group_id}/expenses/{expense_id}/attachments`
- `DELETE /groups/{group_id}/expenses/{expense_id}/attachments/{attachment_id}`
- The same routes are available under `settlements/{settlement_id}` for repayments.

`POST /groups/{group_id}/expenses/ai/parse-image` accepts an image, an instruction, and a desired
transaction type. Gemini reads the bill or payment screenshot and returns the same editable draft
used by text and voice entry. The image is uploaded to Object Storage only after the user reviews
and saves the transaction.

## Google sign-in

Create a Google OAuth **Web application** client and add the frontend origin to its authorized
JavaScript origins. Put only the public client ID in `backend/.env` as `GOOGLE_CLIENT_ID` and in
`frontend/.env.local` as `VITE_GOOGLE_CLIENT_ID`. No client secret or redirect URI is needed for
the Google Identity Services button used here. Apply migration `0012_google_identities` with
`alembic upgrade head` before using the endpoints.

The browser sends Google's ID credential to `POST /auth/google`. FastAPI verifies it and issues
the app's normal access and refresh tokens. A new Google user has no password. If the email
already belongs to a password account, sign in with the password and connect Google in Profile;
the API will not merge accounts based on email alone. The connection uses
`POST /auth/google/link` and `GET /auth/google/status`.
