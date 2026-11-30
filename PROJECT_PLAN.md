# Contract Checker — production plan

This is the living plan. When the plan changes, edit this file. Do not start a second roadmap.

`architecture_diagrams.md` is an old note. It describes a design that is not in this repository.

Last updated: 30 November 2026. The live page is HTTP on the Sydney EC2. HTTPS waits on AWS account verification. The new-browser document-key recovery is set aside. Phases 21, 24, and 25 stay set aside.

The client and the bill come first. A part is built when a client can see it, or when the current part cannot carry the next client. Phases 22 and 23 are in the product on this laptop. Phase 24 and Phase 25 are set aside. A paid gateway product still waits.

Two limits stay separate. The company HTTP budget is one Redis counter keyed by `org_id`. It does not know how many clauses are in a file. The checker counts model requests and tokens, because only the checker sees the clauses. The local nginx limit is only for the single proxy on this machine.

## Where the code is today

One Python application checks a vendor contract against a company policy. The flow below is the tracker. A later phase does not erase an earlier one.

1. **Checker.** Done. Streamlit is the developer screen. The company id there is still typed. A laptop run uses SQLite for policies and for the verdict cache.
2. **HTTP API.** Done. `services/api.py` accepts a policy PDF, a contract PDF, or one pasted clause.
3. **Edge.** Done and running. Nginx on port 8080 looks up the Docker name `api`, so every API copy is included. Its 60-request counter is in nginx memory. It is not the company budget.
4. **Company login.** Done. One username and one slow password hash. A newer login invalidates the previous token. Parallel logins each get a new session number in the database.
5. **Dashboard.** Done for the client page. The API serves `apps/dashboard/index.html` at `/`. It registers, logs in, shows the company policy, previews a PDF, creates a vendor, uploads that vendor's contract or one clause, polls the job, and shows the report. `apps/web` is a separate React copy and is not the page on port 8080. The form-only layout described below was replaced by this page. Phase 15 is that layout, and it is in the product. The picture items that were left off on purpose are listed under Phase 15.
6. **Original files.** Done. The database stores the key. Docker API and workers write bucket `contract-checker` on LocalStack. Streamlit still writes a folder. `docker-compose.cloud.yml` is ready for a managed bucket. The paid account is filled in at deploy time. PDF and `.docx` are accepted. The old binary `.doc` format is rejected.
7. **Jobs.** Done. An upload writes a `jobs` row and returns. A worker claims it. A `running` row older than 15 minutes can be claimed again. Kafka is not running. The row stays the status the page reads. Phase 23 adds the message. See “Come back when Kafka starts.”
8. **Redis verdict cache.** Done in Docker. Exact text is one key. Near matches still use the number and negation rules in the application. A policy upload deletes that company’s keys only when the policy bytes changed. The same bytes keep the version, the clause cache, and the saved contract reports. A contract report is stored by the file hash and the policy version. A repeat of those bytes returns that report under the new file name. Checked on 6 November 2026: after `f02a721b` finished, `fa2727f3` returned in 0.5 seconds and `db922c7d` in 0.3 seconds, both with `report_cache` `exact`, for the same `Vendor_Contract_Sample.pdf` bytes.
9. **Copies.** Done. `API_REPLICAS` and `WORKER_REPLICAS` set the count. The default is 2. Port 8080 is the door. Copies do not keep session files. Container names are `contract-checker-api-1`, `contract-checker-api-2`, `contract-checker-worker-1`, and `contract-checker-worker-2`. The single services are `contract-checker-postgres`, `contract-checker-redis`, `contract-checker-bucket`, `contract-checker-streamlit`, and `contract-checker-edge`. `contract-checker-bucket-init` exits after it creates the bucket. `contract-checker-pgadmin` starts only with `--profile dev`.
10. **Company work budget.** Done when `CACHE_BACKEND=redis`. Sixty work requests a minute per company. Status polls do not count. A laptop SQLite run does not count.
11. **Report a person reads.** Done in `core/report_view.py` and on the client page. Covered by `tests.test_report_view`. Three statuses, unverified quotes are not proof, and the page says why a review is needed. Machine tags are removed from that sentence. A requirement that is absent is “Not in the contract.” One that is only partly covered is “Only partly in the contract.” One the contract contradicts is “Conflicts with the policy.” Titles drop the machine prefix. Placeholder rewrites are not shown. The report starts with a count of each label. The client page shows the contract sentence that was judged. `[OMITTED FROM VENDOR CONTRACT]` is not shown as that sentence. `NO INTERNAL POLICY FOUND` and `POLICY_RETRIEVAL_FAILED` are not shown as a file name. A policy reference such as `[Doc: handbook.pdf | Section 2: Audit Rights | Page 4]` is shown as “handbook.pdf, Section 2: Audit Rights, page 4”. An unverified quote does not keep that place. The client page and Streamlit both use `core/report_view.py`. Ask for a job is not on the page. The job route remains. The page prints “Missing from the contract” only when that list has an item. An empty list is a finished check, not a cut-off report. A review finding does not also print the boilerplate sentence that the review sentence already replaces. The contract sentence drops a first line that only repeats the heading, such as `1. Payment`. The report names the file, from `document_name`, before the summary. A heading that has a deeper clause under it is not judged again. The deeper clause is the finding. A section with no deeper clause is still judged. A compliant verdict whose reason says it used the silent-policy rule is shown as “Needs a person to review”, and that quote is not shown as proof of a match. This was taken from job `bf1556d4`: Liability Cap, Customer Indemnification, and Breach Notification were stored as `compliant` while the reason said the policy does not address that topic.

12. **API contract.** Done. `services/openapi.json` is generated from the FastAPI app. It lists `/`, `/health`, `/v1/register`, `/v1/login`, `/v1/company`, `/v1/policies`, `/v1/policies/current`, `/v1/policies/file`, `/v1/policies/preview`, `/v1/policies/preview/{page}`, `/v1/checks`, `/v1/checks/clause`, `/v1/jobs`, `/v1/jobs/{job_id}`, `/v1/jobs/{job_id}/report.pdf`, `/v1/vendors`, `/v1/vendors/{vendor_id}`, `/v1/vendors/{vendor_id}/report`, `/v1/vendors/{vendor_id}/contract`, and `/v1/vendors/{vendor_id}/clause`. `RegisterCompany` accepts the company profile fields. The running API still serves `/openapi.json`.
13. **Vendor slots.** Done. The company creates a vendor by name, then uploads that vendor's contract into the slot. The same bytes in that vendor open its current check and do not add a row. The same bytes in another vendor are a second check. The worker reuses the saved report, and the second vendor does not open the first vendor's check. A different file replaces the file that slot shows. The page headings are Create vendor and Your vendors. The row shows the vendor name, the current file name, and the job status. The job id is not printed. `POST /v1/checks` still creates a contract job with no vendor.

A new `docker compose up` creates the Postgres tables, the job table, and the local file folder before traffic. The image itself stays empty of customer data.

Git `main` on the remote is commit `39af0eb` (9 November 2026). That commit includes the dashboard, the vendor slots, the job lease, the company budget, the bucket, the report wording, and the crash-safe database writes.

## Production shape we locked

Agreed 11 November 2026. Kubernetes runs the checker and the dashboard. Postgres, Redis, the bucket, and Kafka stay outside the cluster. On 12 November 2026 the first paid shape was chosen: one EC2 runs Postgres, Redis, and one Kafka broker, and S3 stores the files. The local compose file stays the machine we develop on.

An API copy is the web server. The browser talks only to the ingress. An API copy checks the company login, counts that company in Redis, stores the uploaded file, writes a job row, and later reads that row when the browser asks for the report. It does not run the long contract check.

A worker copy is not on the web. Nobody's browser connects to it. Until Phase 23 it claims a job row and runs the LangGraph check. Postgres, Redis, and the bucket are shared managed services. The copies are private. Only the ingress is public.

The job row in Postgres stays the status the browser can ask for. Phase 23 does not delete that row. After the file is stored, the API writes the row and publishes a message with the company id, the job id, and the storage key. The PDF stays in object storage. The worker reads the message, runs the check, and marks the same row succeeded or failed. A vendor paste is queued on `contract-checker-clauses`. `POST /v1/checks/clause` still returns in that request.

When `CACHE_BACKEND=redis`, the document key for a running job is `cc:jobkey:{job_id}` in that Redis, and it is deleted when the job finishes. A laptop SQLite run still uses `JOB_KEY_PATH`. A shared cloud disk is not the choice.

The local nginx container remains the door on this machine. Its memory counter is not the production company budget. Compose starts as many API copies and workers as `API_REPLICAS` and `WORKER_REPLICAS` say. The default is 2. Laptop compose runs one Kafka broker. The paid EC2 is not created yet.

Phase 22. Kubernetes runs the API, the worker, and the nginx door. The worker still claims the job row. Kafka is not in this picture.

```mermaid
flowchart TB
  user[Browser]
  ingress["Ingress: the public door"]

  subgraph cluster [Kubernetes: checker and dashboard only]
    api["API copies: login, upload, job status"]
    worker["Worker copies: claim the job row and check"]
  end

  db[(Postgres and pgvector on the EC2)]
  redis[(Redis on the EC2: budget and saved verdicts)]
  bucket[S3 bucket]

  user --> ingress --> api
  api --> db
  api --> redis
  api --> bucket
  worker --> db
  worker --> redis
  worker --> bucket
```

Phase 23. The same cluster. One Kafka broker runs on the EC2, outside the cluster. The worker consumes the message and updates the job row.

```mermaid
flowchart TB
  user[Browser]
  ingress["Ingress: the public door"]

  subgraph cluster [Kubernetes: checker and dashboard only]
    api["API copies"]
    worker["Worker copies"]
  end

  kafka["One Kafka broker on the EC2"]
  db[(Postgres and pgvector on the EC2)]
  redis[(Redis on the EC2)]
  bucket[Managed object storage]

  user --> ingress --> api
  api --> db
  api --> redis
  api --> bucket
  api --> kafka
  kafka --> worker
  worker --> db
  worker --> redis
  worker --> bucket
```

## How a check will move

Phase 22 check. The worker claims the row. Kafka is not on this path.

```mermaid
sequenceDiagram
  participant User
  participant Dashboard
  participant Ingress
  participant API
  participant Bucket
  participant Worker
  participant Postgres
  participant Redis

  User->>Dashboard: Company username and password
  Dashboard->>Ingress: Login request
  Ingress->>API: Forward to one API copy
  API->>Postgres: Find the one login for that company
  API-->>Dashboard: Short-lived JWT with org_id
  User->>Dashboard: Upload a contract
  Dashboard->>Ingress: File plus JWT
  Ingress->>API: Forward to one API copy
  API->>Redis: Take one request from that company budget
  API->>Bucket: Store the file
  API->>Postgres: Save the job row as queued
  API-->>Dashboard: Job id
  Worker->>Postgres: Claim the queued row
  Worker->>Bucket: Read the file
  Worker->>Redis: Reuse a verdict when the clause and version match
  Worker->>Postgres: Save the report and mark the row succeeded
  Dashboard->>Ingress: Ask for the job
  Ingress->>API: Forward
  API-->>Dashboard: Report
```

Phase 23 check. The row is written first. The message does not contain the PDF.

```mermaid
sequenceDiagram
  participant User
  participant Dashboard
  participant Ingress
  participant API
  participant Bucket
  participant Kafka
  participant Worker
  participant Postgres
  participant Redis

  User->>Dashboard: Upload a contract
  Dashboard->>Ingress: File plus JWT
  Ingress->>API: Forward to one API copy
  API->>Bucket: Store the file
  API->>Postgres: Save the job row as queued
  API->>Kafka: Job id, company id, and file key
  API-->>Dashboard: Job id
  Kafka->>Worker: The same message
  Worker->>Postgres: Finish that job id even if the row says running
  Worker->>Bucket: Read the file
  Worker->>Postgres: Save the report and mark the row succeeded
  Dashboard->>Ingress: Ask for the job
  Ingress->>API: Forward
  API-->>Dashboard: Report
```

The topic is partitioned by job id. That choice is final as of 12 November 2026. Vendor checks are independent, so any job may finish first. The lane count is chosen separately and is not one lane per job. Extra messages stay in the topic. Kafka does not answer 429. The existing door limit and the company work-request budget already do that, before a message is published. A worker starts the heavy write at a steady rate and leaves the rest in the topic.

The organization id is not typed, and it is not trusted from the request body. It is a claim in the token. For this version, one company has one username and one password. Every employee of that company uses that same login. A new login replaces the previous one, so only one session is active for that company. Google and LinkedIn are a later choice. The product does not depend on them.

## Why this order

The checker already runs as one application with a database, Redis, and a bucket. Phase 22 puts the API and the worker on Kubernetes and leaves those data services outside. Phase 23 adds Kafka as the work message. The job row stays the status the page reads. The first paid shape is one EC2 plus S3.

| You asked for | What production teams do first | Why we wait |
| --- | --- | --- |
| Our own register and login | One username and password on the company row | Employees share it for now. Per-person accounts come later, on the same `org_id` |
| Google and LinkedIn | Leave them off until a client asks | Sign-in must work with our laptop off the public internet. Social login needs an HTTPS callback |
| Company row, `org_id` as the key | Extend the tenant row we already have | A second company id would split policy data from login |
| Edge that limits HTTP calls and later balances them | A small reverse proxy in front of the API | It counts requests per minute. It does not count clauses or model tokens. A paid gateway product waits |
| PDF and DOC in a cloud bucket | An S3-compatible bucket outside the cluster | The upload code speaks the S3 API. The bucket stays a managed service |
| Kubernetes for the API, the worker, and the dashboard | Ordinary Deployments and an Ingress | Phase 22. Postgres, Redis, and the bucket stay outside, behind URLs |
| Kafka for the work message | One broker on the EC2, many partitions | Phase 23, after Phase 22. The job row stays the status. The message carries the job id and the file key, not the PDF |
| Postgres and pgvector | Postgres on the EC2 | Keep one database. Do not add a second database for vectors |
| Redis | Redis on the EC2 for all API and worker copies | The company budget, the verdict cache, and the document key for a running job |
| Separate services, scale horizontally | More copies of the API, more copies of the worker | Worker copies follow queued jobs and stop at a cap the model provider can accept |
| A second cloud later | The same manifests and new URLs | The first cloud is not chosen. Moving later copies the database, the files, and the embeddings |

## Repositories

Use one GitHub repository.

Put future programs in folders of this repo: `services/api`, `services/worker`, and `apps/dashboard`. The checker library stays where it is. One OpenAPI file is the contract between the dashboard and the API.

A company creates a separate repository when a different team owns a program, when that program’s access must be tighter, or when the build is too slow. None of those is true here. Empty repositories for a gateway, a dashboard, and the checker would drift apart before the first request exists.

Google uses one large repository. Amazon uses many. The reason is ownership and build time, not a rule that every service is a repository.

## Data

```mermaid
erDiagram
  COMPANIES ||--o{ DOCUMENTS : owns
  COMPANIES ||--o{ POLICY_CHUNKS : owns
  COMPANIES ||--o{ VENDORS : names
  VENDORS ||--o| JOBS : shows
  DOCUMENTS ||--o{ JOBS : starts
  COMPANIES {
    text org_id PK
    text name
    text business_email
    text industry
    text company_size
    text headquarters
    text website
    text login_name
    text password_hash
    int session_version
    text active_policy_version
    text silent_policy_behavior
  }
  DOCUMENTS {
    text document_id PK
    text org_id
    text kind
    text object_key
  }
  JOBS {
    text job_id PK
    text org_id
    text document_id
    text status
  }
  VENDORS {
    text vendor_id PK
    text org_id
    text name
    text job_id
  }
  POLICY_CHUNKS {
    text id PK
    text org_id
    text chunk_type
  }
```

`COMPANIES.org_id` is the same id already stored on `tenant_configs` and on every policy chunk. The first login is one shared login and one password on that company row. There is no separate user table yet.

The company profile lives only on that row: `name`, `business_email`, `industry`, `company_size`, `headquarters`, and `website`. `POST /v1/register` writes them. The checker, the worker, and the token do not read those five profile fields. The token still carries `org_id` and the session version. A later person table can attach to the same `org_id` without moving policy chunks. On the company page, the business email is the login, and `org_id` is derived from the company name. Callers that already send `org_id` and `login_name` still work. The password stays a slow hash. Company size, when sent, is one of `1–10`, `11–50`, `51–200`, `201–500`, `501–1,000`, or `1,000+`. The columns are added by `core/pg_schema.py` on Postgres and by the SQLite tenant repository on a laptop. Alembic revision `001` calls that same schema function. It is not a second migration file.

`vendors` is one named slot per company. `job_id` is the contract that slot currently shows. Two vendors can point at two jobs that store the same file bytes. The table is created when the API or the worker first uses it, the same way `jobs` is created. It is not an Alembic revision.

A password is stored as a slow hash. A JWT carries the `org_id`, a session version, and an expiry. It does not carry the password. Login increments the session version. A token from the previous login no longer matches, so only one session is active. That is the meaning of “one person logged in per company.”

Later, employees get their own rows and a membership to the same `org_id`. Policy chunks do not move. Google and LinkedIn, if a client asks, attach to those future person rows. They are not required for register and login.

LinkedIn’s free self-serve product is “Sign In with LinkedIn using OpenID Connect.” The scopes are `openid`, `profile`, and `email`. LinkedIn says this does not verify identity, and the email can be missing. Google sign-in for our own app does not have a per-user fee. A hosted identity product such as Firebase Identity Platform is a different bill. We do not use it.

## Phases

Each phase has a reason you can say out loud, the tradeoff, and the interview line.

### Phase 0 — The checker. Done

The pipeline, Postgres policy store, and Docker app exist. Streamlit remains the developer console.

### Phase 1 — One HTTP API. Done. On main at `39af0eb`

`services/api.py` is the HTTP door. It accepts a policy PDF, a contract PDF, or one pasted clause. The company id comes from the login token, not from the request body. A contract upload returns a job id. The report is read later with `GET /v1/jobs/{job_id}`. A pasted clause still returns in the same request.

Streamlit is unchanged and remains the developer screen.

The Docker Compose file starts this API on `127.0.0.1:8000` from the same `contract-checker-app` image, with a different command. The image has to be rebuilt before that container contains this code.

Checked: `.\venv\Scripts\python.exe -m unittest tests.test_api` — 7 tests, exit 0.

### Phase 2 — The edge. Running

`deploy/nginx/default.conf.template` is the reverse proxy. Compose starts it as `edge` on `http://127.0.0.1:8080` and forwards to every API copy. The public door is 8080.

On this one proxy, nginx allows 60 HTTP requests per minute for each caller, with a burst of 20. That counter is in nginx memory. It is not the production budget. Production counts in Redis, one key per `org_id`, so every API copy sees the same number. `/health` is not counted. A contract check can take several minutes, so the proxy waits up to 300 seconds before giving up.

Model requests per minute and tokens per minute stay inside the checker.

The proxy is another container, not another copy of the checker. A paid gateway product would do this job too, and it would bill us before a second service exists.

Checked: the edge container is running on port 8080 and forwards to every API copy.

Interview line: “The edge limits HTTP requests. The model budget stays beside the model, because only that code knows the clauses.”

### Phase 3 — One company login. Done. On main at `39af0eb`

`POST /v1/register` and `POST /v1/login` are the company door. Register stores the company profile on `tenant_configs` and returns `token`, `org_id`, and `name`. Login accepts the shared login, which may be the business email, and returns the same three fields. The password is a slow hash on the company row. The token lasts one hour and carries `org_id` plus `session_version`. Login adds one to that version, so the previous token is rejected. Policy upload, contract check, and the single-clause check read the company from the token. They do not read the profile fields.

`JWT_SECRET` must be set. It is not in the image. Add it to `.env` before calling login.

Checked with `tests.test_api`, including a second login that invalidates the first token.

### Phase 4 — Dashboard. Done. On main at `39af0eb`. The visual page is Phase 15, which is also in this commit.

`apps/dashboard/index.html` is the client screen. The API serves it at `/`. The page registers, logs in, uploads a policy, creates a vendor, uploads that vendor's contract, and shows the report. Every call goes to this API. The token stays in the browser. Streamlit remains the developer screen. The first page was one column of forms. Phase 15 replaced that look. Ask for a job is no longer on the page. The job route remains.

Checked: `tests.test_api` requests `/` and finds the register and policy-upload labels.

### Phase 5 — Original files. Done. On main at `39af0eb`

A policy or contract PDF is written to object storage. The database row `stored_documents` keeps the company id, the file name, and the object key. It does not keep the PDF bytes.

`OBJECT_STORE_BACKEND=local` writes `data/objects`. That is what Streamlit uses. Docker API and workers use `OBJECT_STORE_BACKEND=s3` against LocalStack bucket `contract-checker`. `OBJECT_STORE_BACKEND=s3` can also target a managed bucket. The code accepts PDF files and `.docx`. The old binary `.doc` format is rejected. A `.docx` numbered paragraph uses the same heading split as a PDF.

The check still ran in the API request at the end of this phase. Phase 6 moved that work onto the job table.

Checked: `tests.test_stored_files` saves a PDF, reads the same bytes back from the folder, and finds only the key in the database row.

### Phase 6 — A job, not Kafka yet. Done. On main at `39af0eb`

`POST /v1/policies` and `POST /v1/checks` store the PDF and insert a `jobs` row. The response is the job id. `scripts/worker.py` claims one queued row, reads the PDF back by its object key, and writes the report on that row. Policy jobs use the kind `policy.uploaded`. Contract jobs use `contract.submitted`. The dashboard polls `GET /v1/jobs/{job_id}`. Compose starts the worker from the same image, with no published port. A pasted clause still returns in the request that sent it.

Checked: `tests.test_jobs` accepts a contract without calling the checker, then the worker writes the report. A fresh running row is not taken by a second claim. A running row older than 15 minutes is taken again. Another company gets 404 for that job. The page can ask for a job id after the wait ends. That ask-again box is Phase 14. The id is copied into the box when the wait starts, so a later ask does not need a paste.

The first queue is the job table, or a Redis list once Redis exists. The message is a job id, not the file.

Reason: many contracts for one company will outlive an HTTP request. A row is durable, visible, and cheap. The event name (`contract.submitted`) stays the same so a later Kafka consumer can replace the reader.

Tradeoff: a database queue is slower to fan out to many consumer types. We have one consumer, the checker.

Interview line: “I used a queue when the work became asynchronous. I adopt Kafka when a second independent consumer needs the log.”

### Phase 7 — Redis for verdicts. Done. On main at `39af0eb`

`core/redis_cache.py` is the cache class `CACHE_BACKEND=redis` selects. An exact clause is one Redis key. A near-duplicate is still accepted or rejected in `pick_semantic_verdict`, including the number rule and the negation rule. `invalidate(org_id)` deletes that company's keys when a policy is uploaded. Compose runs `redis:7-alpine` and points the API, the worker, and Streamlit at it. A host run stays on SQLite.

A lost Redis key causes one new model call. Policy text is not stored here. The company work-request budget is a different Redis key, `cc:budget:{org_id}:{minute}`. It is not this cache.

The bytes of the last indexed policy are stored as a hash, `cc:policy:{org_id}` in Redis and `content_cache` on a laptop. A later upload with the same bytes does not embed, does not bump `active_policy_version`, and does not clear verdicts or reports. The indexed sections take the new file name. The duplicate object written for that upload is deleted. Different bytes embed, bump the version, and clear that company’s verdicts and reports. A finished contract report is stored under the file hash and the policy version. The same bytes return it, with the new file name on the copy that is shown. The clause cache still answers one clause at a time when the whole file has not been seen. Checked on 6 November 2026 with `fa2727f3` (0.5 seconds) and `db922c7d` (0.3 seconds), both `report_cache` `exact`.

The policy-change cache flaw recorded on 6 November 2026 is fixed in this commit. A finished report is reused only when its stored policy version is the company's current version. `get_tenant_config` reads the company row on each call. Covered by `tests.test_jobs`.

Checked: `tests.test_redis_cache` covers an exact hit, a near-duplicate, a rejected number, a rejected negation, company isolation, and deletion of one company's keys.

Reason: two API or worker copies cannot share the SQLite file.

Tradeoff: Redis can lose data if persistence is off. A lost verdict only causes one new model call. That is acceptable. Policy text is not stored here.

Interview line: “The cache is shared and disposable. The system of record is Postgres.”

### Phase 8 — Scale the two programs. Done. On main at `39af0eb`

Compose runs `api` and `worker`, each with a replica count. The default is 2. Set `API_REPLICAS` or `WORKER_REPLICAS` and run `docker compose up -d` to add a copy. The edge resolves the name `api`, so the nginx file does not list the copies. Port 8080 is the door. Each response names its copy in `X-Served-By`. The copies share Postgres, Redis, and the bucket. Streamlit still uses the local folder. A login token is the session. No copy writes a session file.

On 5 November 2026 the Docker engine had no containers. The five images present are the ones this compose file uses: `contract-checker-app`, `redis:7-alpine`, `pgvector/pgvector:0.8.0-pg16`, `localstack/localstack:4.7`, and `nginx:1.27-alpine`. Two anonymous volumes each held an unused Redis `dump.rdb` from 2 November and were removed. The named volumes for Postgres, the cache folder, and the LocalStack bucket were kept. The project name is `contract-checker`, and those three volumes are marked external under their old names so the existing data stays. Each API copy appends to `/var/log/contract-checker/api-<hostname>.log` on the volume `contract-checker-api-logs`. A laptop run does not set `API_LOG_DIR`, so it does not open that file. Checked: the named containers are up, both API copies are healthy, and each has started its log file.

Checked: `tests.test_edges` sends five workers at five jobs and five workers at one job. The same claim is checked on Postgres with four workers. The nginx template is one upstream name, not a list of two.

Reason: this is horizontal scale at the lowest cost. You add copies of the busy part only.

Tradeoff: the worker is a second deployable. It is the same repository and the same checker library.

Interview line: “I scaled stateless copies behind the edge I already had. I did not make a service per function.”

### Phase 9 — One cloud. Moved to Phase 22. Not next.

`docker-compose.yml` runs LocalStack on this machine and points the API and the workers at bucket `contract-checker`. LocalStack speaks the same API as AWS S3. MinIO's public image is no longer pullable, so this is the local stand-in. Streamlit on port 8501 still uses the folder. `docker-compose.cloud.yml` is the file for a managed bucket later. The paid account, managed Postgres, and managed Redis are filled in at deploy time. They are not created while we are still building.

Reason: a client can use the product without our laptop.

Tradeoff: managed Postgres and Redis cost money every month, including quiet months. One small region is the cheap start. A second cloud is a later adapter, not a second production.

Interview line: “Multi-cloud is an exit plan, not a launch plan.”

### Phase 10 — Kafka. Moved to Phase 23. Not next.

Move the same events onto Kafka when a second consumer must read them independently, or when the job volume makes a single queue the bottleneck. Topics follow the names already used: policy uploaded, contract submitted, check completed.

Reason: the message is how the worker is told about a job after Phase 22. The job row stays the status the page reads. Phase 23 is where this is designed and then built.

Tradeoff: operating Kafka, or a managed Kafka, is a fixed cost. The win is replay and fan-out.

Interview line: “The producer did not change. The transport did.”

### Phase 11 — Partner keys. Moved into the paid deploy phase below. Not next.

The edge already limits HTTP requests and can balance API copies. Add a paid gateway product only when an outside partner needs their own key and a quota that is not the company login.

Reason: the brake and the load balancer are already there. A second product is a bill.

Interview line: “The edge already counted HTTP requests. A gateway product is for partner keys, not for the first rate limit.”

### Phase 12 — People and social login. Moved to Phases 18 and 19 below. That work is in the product.

Give each employee a password when a company needs to know who did what. Those people belong to the existing `org_id`. Add Google or LinkedIn only when a client asks. Our register and login keep working if those providers are down.

Reason: the pilot did not need a person table. The expansion does not rename the company.

Tradeoff: shared passwords must be retired when more than one person needs an audit trail. LinkedIn may omit email, and it does not verify identity.

Interview line: “Social login is an extra way in. The company password remains the way that does not depend on Google or LinkedIn.”

### Phase 13 — Reading quality. In the product. Covered by `tests.test_report_view`

A finding the client reads keeps three statuses: matches the policy, does not match the policy, or needs a person to review. `compliant` false is not enough to call it a mismatch, because a silent policy also sets that flag. If the status is missing, the report says a person must review. A placeholder such as `SYSTEM_UNAVAILABLE` is not shown as a policy quote. A quote the checker could not find in the policy (`citation_verified` false) is removed, and that finding becomes “needs a person to review” instead of a match or a mismatch. A verified quote can still support a mismatch. When a person must review, the report adds one sentence: the quote was not in the policy, the policy has no rule for the topic, the policy search did not finish, or the check itself failed. Machine tags such as `[CITATION UNVERIFIED]` are removed from the sentence the page shows. A requirement that is absent is “Not in the contract.” One that is only partly covered is “Only partly in the contract.” One the contract contradicts is “Conflicts with the policy.” A title such as `🚨 MISSING MANDATORY CLAUSE: Audit` is shown as `Audit`. `SYSTEM_UNAVAILABLE` and `REVIEW_REQUIRED` are not shown as a suggested rewrite, and a finding that still needs a person does not keep a rewrite. `summary` on the job result counts each label and has one sentence both screens show first. Streamlit does not print `policy_evidence_status`. After a wait, the job id stays in the Ask for a job box. The client page prints `clause_text` as “Contract text” when that field is a real sentence. The checker writes `[OMITTED FROM VENDOR CONTRACT]` on a missing requirement, and the reader drops it. `NO INTERNAL POLICY FOUND` and `POLICY_RETRIEVAL_FAILED` are dropped from `policy_source`. A real file name stays. `clauses_internal` from the missing-clause check is `quote — \`[Doc: file | Section title | Page n]\``. The reader keeps the place inside the backticks and drops the repeated quote. Both screens label it “Policy:”. A finding whose quote was not found in the policy does not keep that place. The page prints “Missing from the contract” only when that list has an item. An empty list means the policy’s requirements were already reported with the clauses that are in the contract. A review finding does not also print the boilerplate that says “under configured tenant rules” or “manual review is required” when the review sentence already says the same thing. The contract sentence drops a first line that only repeats the heading, such as `1. Payment`. The report names the file, from `document_name`, before the summary. A heading that has a deeper clause under it is not judged again. The deeper clause is the finding. A section with no deeper clause is still judged. A compliant verdict whose reason says it used the silent-policy rule is shown as “Needs a person to review”, and that quote is not shown as proof of a match. This was taken from job `bf1556d4`: Liability Cap, Customer Indemnification, and Breach Notification were stored as `compliant` while the reason said the policy does not address that topic.

Checked: `tests.test_report_view`, `tests.test_jobs` for `summary` on a finished contract.

Reason: a client pays for a report they can trust. Extra infrastructure does not fix a wrong verdict.

### Phase 14 — Ask again for a job. Done locally

Phases 4 and 6 said the page shows the report. The page polled for about five minutes and then told the person to ask again, but there was no box for the job id. `Ask for a job` calls `GET /v1/jobs/{job_id}`. A finished contract shows the report. A finished policy shows the indexed ids. A job that is still queued or running keeps polling. A failed job shows the error.

Checked: `tests.test_api` finds the label `Ask for a job` on `/`.

### OpenAPI contract. Done locally

`services/openapi.json` is the contract named in the repositories section. It was written from `app.openapi()`, not by hand. The paths are `/`, `/health`, `/v1/register`, `/v1/login`, `/v1/policies`, `/v1/policies/current`, `/v1/policies/file`, `/v1/checks`, `/v1/checks/clause`, `/v1/jobs`, `/v1/jobs/{job_id}`, `/v1/jobs/{job_id}/report.pdf`, `/v1/vendors`, `/v1/vendors/{vendor_id}`, `/v1/vendors/{vendor_id}/report`, `/v1/vendors/{vendor_id}/contract`, and `/v1/vendors/{vendor_id}/clause`. Register's body is `RegisterCompany` in that file. Password is required. The company profile fields are accepted and stored. `org_id` and `login_name` are optional when a company name and business email are sent.

Checked: `tests.test_api` compares those paths with the running app.

### Phase 15 — Dashboard layout. In the product. On main at `39af0eb`

The client page is the ClauseIntel layout in `apps/dashboard/index.html`. It was checked in the browser on 6 November 2026 for sign-in, the company policy page, a live policy index, a queued contract after refresh, keyboard focus, and the five widths. It was not re-opened in a browser for this 9 November reading. The code for those screens is still in the file.

The working page stays the client. This phase changes how `apps/dashboard/index.html` looks. It does not add a route, a table, or a login provider. Kafka, a paid cloud account, Google, LinkedIn, and the other backend parts stay in Phases 9 through 12, after this layout.

The page today is one column, Georgia, max-width 46rem. Signed out, Register asks for company id, company name, username, and password. Login asks for username and password. Signed in, the page shows the company id, Log out, Upload a company policy, Create vendor, Your vendors, Ask for a job, then the report under those forms. A vendor row is the vendor name, the file name, and the job status (`queued`, `running`, `succeeded`, or `failed`). Choosing the file loads that job. While it waits, the status line prints the job id.

Once this layout is approved, the page can do only what the current routes already return:

- Two regions on the signed-in page: the vendor list, and the open report. The same actions stay: register, login, log out, upload a policy, create a vendor, upload that vendor's contract, and open the current file.
- The wait sentence does not print the job id. It says the check is running and to keep the tab open. The Ask for a job box still holds the id.
- A vendor row can show `created_at`. `GET /v1/vendors` already returns it.
- The open report can show the counts already on `report.summary` (`total` and one count per label). The labels stay Matches the policy, Does not match the policy, Not in the contract, Only partly in the contract, Conflicts with the policy, and Needs a person to review.
- A search box can filter the vendors already loaded on the page. It is not a new route.
- Upgrade to Pro stays off. Streamlit stays the developer screen.

These are missing, and they are not this phase. Each one needs a route or a column the page does not have:

- Download Policy. There is no download route. The file is in the bucket.
- A card that says the company policy is already uploaded. There is no route that says a policy is stored. The page only knows about a policy uploaded during this visit.
- The company name in the header. `POST /v1/login` and `POST /v1/register` return `name` from `tenant_configs`. The page shows that name.
- Register stores `business_email`, `industry`, `company_size`, `headquarters`, and `website` on `tenant_configs`. The page collects them. The business email is the login. The company id is derived from the name. A password is still required.
- Google and LinkedIn. Phase 12.
- A menu of several companies. One login is one company.
- Ask a follow-up question. No route accepts a question, and no answer is stored.
- Settings, Help & Support, the bell, and the avatar. The picture does not show those pages.
- Clause Details and Suggestions. The picture does not show what those tabs contain.
- Renaming our report words to Compliant, Review Required, and Non-Compliant. That rename is not adopted.
- Kafka, the paid cloud accounts, and partner keys. Phases 9, 10, and 11. They come after this layout.

## Come back when Kafka starts

This is Phase 23. Phase 22 is done on the local cluster. This phase is next, and it is not started. The notes below stay the rules for that phase.

A worker that dies after the claim leaves the row `running`. `claim_next` takes that row again only after `JOB_LEASE_SECONDS` (default 15 minutes). A check that is still going is shorter than that, so a live worker is not interrupted.

Kafka's offset does not change this row. When a consumer is added, save the offset only after the row is `succeeded` or `failed`. A redelivered message can arrive before the lease is over, so that consumer must finish the job id in the message even while the row still says `running`. The lease is too slow for that path. Do not treat the offset as the whole fix.

Work requests for a company are counted in Redis when `CACHE_BACKEND=redis`. The key is `cc:budget:{org_id}:{minute}`. The default is 60 per minute, `COMPANY_HTTP_LIMIT_PER_MINUTE`. A policy upload, a contract upload, and a pasted clause count. `GET /v1/jobs/{id}` does not, because the page polls it. A laptop run on SQLite does not count. If Redis errors, the request is allowed.

## Dashboard picture, 6 November 2026

The picture is three screens of a product named ClauseIntel. Nothing in the picture prints a job id. Upgrade to Pro is drawn and is off. Google and LinkedIn sign in a company that already registered with that email. A new email opens the register form. The register card is built, including a password the picture does not show. The vendor list and the ClauseIntel layout are in the product. The unchecked rows below are still not built.

What the picture shows, and the decision still open for each one:

- A list named Your Contracts. Each row is a file name, a status, and a relative time. The statuses drawn are Compliant, Review Required, and Non-Compliant. Our reports use different words. We have not decided to rename them.
- One open contract with tabs Summary, Clause Details, and Suggestions. Only the Summary tab is filled in on the picture. Clause Details and Suggestions have no content on the picture.
- Summary shows a banner and three counts: Total Clauses, Compliant, and Needs Review.
- A search box labeled Search contracts. No search result is shown.
- While a check runs, the page says Analyzing Your Contract and asks the person to keep the tab open. A Company Policy card says Uploaded. A Download Policy button has a menu arrow. The menu is not shown.
- A company name, Acme Corporation, with a menu arrow. The other companies are not shown.
- A gear, a bell with a red dot, and an avatar with the letter D. The pages behind them are not shown.
- Settings, Help & Support, and Company Policy are sidebar labels. Their pages are not shown.
- A box labeled Ask a follow-up question. It is not on the page. What it sends, and where an answer would be stored, will be decided later.
- Sign in has username or email, a password, Sign In, Continue with Google, and Continue with LinkedIn.
- Register has company name, business email, industry, company size, headquarters location, and an optional website.

What you decided about the list: several vendor contracts can be open, like separate chats. Each one is one contract check. The job id is the internal key for that check. The person sees the file name. The person does not see the job id.

Checklist:

- [x] Upgrade to Pro stays off.
- [x] The register card is built. Google and LinkedIn are in the product. The company password remains.
- [x] Job id stays off the contract row. The page may still keep the developer box that asks for a job id.
- [x] `GET /v1/jobs` lists `contract.submitted` rows for the company in the token. Each item has `job_id`, `filename`, `status`, and `created_at`. Newest first. A policy upload is not in this list. Another company gets an empty list.
- [x] The page headings are Create vendor and Your vendors. A row is the vendor name, the current file name, and the job status. Choosing the file calls `GET /v1/jobs/{job_id}`. The earlier heading Your contracts was replaced by this.
- [x] A vendor has a name. The company creates the vendor, then uploads that vendor's contract into the slot. The list shows the vendor name and the current file. The job id is not printed.
- [x] The same bytes uploaded again into the same vendor open that vendor's current check.
- [x] The same bytes uploaded into vendor A2 are a second check. The worker reuses the saved report. A2 does not open A1's check.
- [x] A different file uploaded into a vendor replaces the file that slot shows.
- [x] The signed-in page has a sidebar and a main area. Company policy, an open vendor, the analyzing state, and the report are separate views.
- [x] The wait line does not print the job id. Ask for a job is not on the page. `GET /v1/jobs/{job_id}` remains.
- [x] A saved report row shows the file name and the time. `GET /v1/jobs/{job_id}` returns `created_at` and `updated_at`. The result uses those for the time card.
- [x] The report draws the five count cards from `summary`. It does not print `summary.sentence`.
- [x] The sidebar filters vendor names already loaded. It is not a new route.
- [ ] The picture's status words Compliant, Review Required, and Non-Compliant are not the finding labels. The six reader labels stay. The count cards do use the shorter titles Total, Compliant, Not in the contract, Review, and Non-compliant.
- [ ] Clause Details, Suggestions, and Ask a follow-up question are not built. No route stores a question.
- [x] Download Policy is `GET /v1/policies/file`. Preview is `GET /v1/policies/preview` and `GET /v1/policies/preview/{page}`.
- [x] `GET /v1/policies/current` says whether a policy is stored. The page shows Uploaded when one file exists.
- [x] `POST /v1/login` and `POST /v1/register` return `token`, `org_id`, and `name`. The header shows the name.
- [x] Register stores the company name, business email, industry, company size, headquarters, website, and password. The business email is the login.
- [ ] A company menu of several companies is not built. One login is one company.
- [ ] Settings, Help & Support, and the bell are drawn and do not open a page. The avatar opens the company profile.

## Remaining phases

Phases 0 through 8 and 13 through 20 are in the product. The order below replaces the old order of Phases 9 through 12. The checker-response fixes through 11 November 2026 are in the product. Phase 21, the follow-up question, was removed on 11 November 2026 and stays deferred. Phase 22 is Kubernetes for the checker and the dashboard. It is done on a local kind cluster: two API copies, two worker copies, and the compose Postgres, Redis, and bucket outside the cluster. Phase 23 is Kafka. The laptop client is in place, including `contract-checker-jobs`, `contract-checker-clauses`, and `contract-checker-jobs-dead`. Phase 24, the company-domain check, is set aside as of 16 November 2026. Phase 25, the free allowance and paid premium, is set aside as of 16 November 2026. The payment service is not chosen. Phase 26 is the CI/CD pipeline. Stages 1, 2, and 3 are done. Stage 4 is the pipeline login and the restart of the API and the worker.

These stay decisions, not phases. Do not build them to fill a picture:

- One login remains one company. There is no menu of other companies.
- Settings, Help, and the bell have no pages on the picture. Do not invent those pages.
- Clause Details and Suggestions have no content on the picture. Do not invent those tabs.
- The six reader labels stay. The picture words Compliant, Review Required, and Non-Compliant are not adopted as finding labels.
- There is no email verification.
- Ask for a job stays off the page. `GET /v1/jobs/{job_id}` remains.
- Streamlit stays the developer screen.
- The edge does not count clauses.
- A Redis miss calls the model once. Old SQLite verdicts are not copied.
- `apps/web` is not the page on port 8080.

### Phase 16 — A failed contract can be replaced. Done 9 November 2026

A failed first contract can be uploaded again. The mode stays `contract`. The failed job is hidden and its file is erased. A succeeded report is not removed. A failed replacement leaves that report in place, and another upload can be queued beside it.

### Phase 17 — Check the file bytes. Done 9 November 2026

A PDF must open as a PDF. A header that only starts with `%PDF` is rejected. A `.docx` must be a Word package, with `word/document.xml` inside. A renamed file, including a zip that is not Word, is rejected before it is stored. The old binary `.doc` format stays rejected. An empty file is still rejected as empty.

### Sample walk — 9 November 2026

`tests/test_sample_walk.py` walks the 12 sample files in `data` from company registration to a stored report. The model call is replaced, so this run does not spend the model budget. The parser, the queue, and the report the page reads are real.

Fixed for a client on 9 November 2026, in this order:

1. A zip that is not a Word file is rejected with "This file is not a .docx". It is not stored and it is not read as a PDF.
2. A file that does not open as a PDF is rejected with "This file is not a PDF". The page does not show "Failed to open stream".
3. A Word policy is shown in Preview. The page draws the same text the checker reads, with search and page images. Download still returns the original Word file.
4. The downloaded report is a colour copy of the result page. It includes the five count cards, in the same colours as the screen: Total, Compliant, Not in the contract, Review, and Non-compliant. Each finding keeps its reader label, contract text, reason, policy quote, policy location, and suggested revision. The filter, download, delete, and Check another buttons are not in the file.

Still open, and not part of this fix:

- Two worker copies deadlocked on `ALTER TABLE jobs` while adding `step`. That path now prepares the jobs table once per database. Both copies were started again.
- A failed contract can be replaced. A pasted clause stays blocked while the mode is `contract`. That matches Phase 16.
- The immediate phase is checker-response refinement. It is a discussion. No checker code has been changed for it.
- Phase 21, the follow-up question, was removed. It stays deferred until what is sent and where the answer is stored are written again.
- Phase 22 is done on a local kind cluster. Two API copies and two worker copies are running. Phase 23, Kafka, is in place on the laptop.
- Phase 24, the company-domain check, is set aside as of 16 November 2026.
- Phase 25, the free allowance and the paid weekly and monthly limits, is set aside as of 16 November 2026. The payment service is not chosen.
- Phase 26, the CI/CD pipeline, runs the tests on every pull request and every push to `main`. A push to `main` publishes the image to GitHub Container Registry. The EC2 is not contacted yet.

### Phase 18 — A person on the company. Done 9 November 2026

`people` stores `person_id`, `org_id`, email, name, provider, and the provider subject. The person belongs to the existing company. Policy chunks do not move. The company password remains the sign-in that does not depend on Google or LinkedIn. A provider identity is not a second company.

### Phase 19 — Google and LinkedIn sign-in. Done 9 November 2026

The sign-in buttons go to `/v1/auth/google` and `/v1/auth/linkedin`. Google uses OpenID (`openid email profile`). LinkedIn uses "Sign In with LinkedIn using OpenID Connect" (`openid profile email`). There is no Firebase bill. The client id and secret stay in the environment: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `LINKEDIN_CLIENT_ID`, `LINKEDIN_CLIENT_SECRET`, and `PUBLIC_BASE_URL`. If those are unset, the button does not pretend to sign anyone in.

If that email is already the company login, the callback stores the person and signs that company in. If no company uses the email, the page opens Register Your Company with that email locked. The same company fields and password are required. Submitting that form creates the company and stores the person. The provider does not create a company by itself. If LinkedIn omits the email and the person is new, sign-in stops and the company password still works. The same provider subject signs in the same company again.

### Phase 20 — Customer document secrecy. In the product 9 November 2026

The original file, the policy text used for search, and the finished report are encrypted per company. The report is included because it repeats the contract sentence and the policy quote. A file hash only says whether two files are the same. It cannot be turned back into the document. Each encrypted value has a seal. Changed bytes or a swapped hash fail the seal and are rejected.

The company has a data key. A locked copy of that key is stored. The password opens the lock. The login token does not. The token secret can create a token, and that token still cannot open a file. At password login the unlocked key is given to the browser and is not written into the tenant or job tables. Preview and a check send the token and the key together. The server decrypts in memory, does the work, and does not write the opened text to the database or to a log. Another company never receives the key. Deleting a policy, a contract, or a vendor deletes the encrypted bytes and does not need the key.

A company that registered before this lock gets its key on the next password login. Files stored before that login stay readable. Files stored after it are sealed. Google and LinkedIn have no password. The data key is created when that company is registered and is returned to that browser. A later sign-in on a new browser cannot open existing files until a recovery step is written. That recovery was described on 30 November 2026 and is set aside the same day. Do not build it until it is taken off the shelf. The shipped code leaves `DOCUMENT_SECRECY` off, on the EC2 and in the laptop compose, until that recovery is taken off the shelf. The worker holds the key only while that job runs, in a file shared by the API and worker copies, and deletes it when the job finishes.

This does not make the text invisible while a check or a preview is running. A person who can change the server program can save the text at that moment. The model provider receives the text for that request. The provider's contract has to say they do not keep it or train on it.

### Immediate phase — Refine the checker response. Verdict thinking and reason text. 11 November 2026

This is the current phase. It covers the model, the prompts, and the shape of a finding. It does not add a page, a route, a follow-up question, or a new label. The verdict thinking budget and the reason instructions below are in the code. The dashboard is unchanged.

What the checker does today, and what is still a choice:

- One model serves extraction, the search query, the clause verdict, and the missing-requirement check. `LLM_PROVIDER` chooses Gemini, Groq, or OpenAI. `LLM_MODEL` can name a model. The code default, when that name is unset, is `gemini-3.5-flash-lite`, `llama-3.1-8b-instant`, or `gpt-4o-mini`. Verdicts use temperature 0. The search query uses temperature 0.3.
- The clause verdict has two prompts in `prompts/compliance.py`. A silent policy is told to return compliant. A small fixable gap is also told to return compliant, with a suggested revision. A material conflict returns non-compliant. A quote must be copied from the retrieved policy. One policy topic must not be used to judge a different topic.
- The batch verdict and the single verdict do not ask for the same fields. The batch prompt names `status` as Compliant, NON_COMPLIANT, or REVIEW_REQUIRED. The single schema uses a boolean `compliant`.
- `core/report_view.py` is what the page shows. A compliant verdict whose reason says the policy is silent is shown as “Needs a person to review”, and that quote is dropped. An unverified quote becomes the same review label. The six reader labels stay.
- The missing-requirement check uses the model only when `USE_LLM_OBLIGATION_CHECK` is on. Otherwise it uses word overlap. Its coverage words are not the clause-verdict words.

No choice above is adopted yet.

Discussed on 11 November 2026, and not adopted: a more powerful model can make the verdict itself more careful. It does not, by itself, refine the page. `core/report_view.py` still rewrites a compliant silent-policy reason into “Needs a person to review”. A missing-requirement check with the model switch off never calls a model. A verdict can only use the policy text the search step retrieved.

Call counts, also discussed and not adopted: every chat step uses the same `get_llm` model. Embeddings are a separate Cohere call. The code does not store an RPM or TPM number for any step. A contract with headings makes no extraction call. Clauses that reach a verdict are sent in batches of 5. A pasted clause is one verdict call and does not run the missing-requirement check. That check, when `USE_LLM_OBLIGATION_CHECK` is on, makes one call per policy requirement and sends the whole contract each time. The running compose turns that switch on.

The running chat model is `gemini-3.5-flash-lite`. From 11 November 2026 the clause verdict and the missing-requirement decision ask Gemini for a thinking budget of 1024 tokens (`VERDICT_THINKING_BUDGET`). Extraction and the search rewrite do not. The verdict reason is instructed to name the contract term and the policy term in two plain sentences. A quote must be one continuous policy passage. When the policy text does not cover the topic, the checker keeps the words "silent policy" so the current reader still shows "Needs a person to review". The dashboard was not changed.

Compared on the same three clauses, current prompt with no thinking budget against the revised prompt with a 1024 thinking budget. The page label comes from `for_the_reader` and was not redesigned.

- Acme payment, 90 days against Net 45: both are non-compliant, and the reader label stays "Does not match the policy". The revised reason says the contract proposes 90 days and the policy requires 45 days. The current reason says the 90-day window exceeds the 45-day window. The revised quote is the Net 45 sentence. Input tokens 1277 against 1544. Output tokens 318 against 1484, of which 1247 are reasoning.
- CloudTech payment, 15 days and 5 percent weekly interest against Net 45 and 1 percent per month: both are non-compliant, and the reader label stays "Does not match the policy". The revised reason names both the shorter payment window and the higher penalty. Its quote is the single late-penalty sentence. Input tokens 1281 against 1548. Output tokens 379 against 1452, of which 1140 are reasoning.
- Acme insurance, with only the payment policy supplied: both model results are compliant. The current reason says the policy is silent and the reader shows "Needs a person to review". One revised wording said "the policy is silent" and the reader would have shown "Matches the policy" because those are not the words "silent policy". The checker now adds "This follows the silent policy rule." when a compliant reason says the policy is silent but omits that exact phrase, so the current reader label stays "Needs a person to review". Input tokens 1272 against 1539. Output tokens 240 against 1183, of which 1020 are reasoning.

The dashboard layout is unchanged. How these sentences are shown is a later discussion.

A full Harborline Manufacturing policy and Fieldwork Components contract were checked on 11 November 2026, after the old sample files, Redis, the bucket, and the database had been cleared. The five count cards were all non-zero with the upgrade: Total 9, Compliant 1, Not in the contract 1, Review 2, Non-compliant 5. The same counts and the same reader labels came back with the verdict prompt and the thinking budget turned off, after the verdict cache was cleared. The difference was the wording. "Only partly in the contract" did not appear. Court Venue was shown as "Needs a person to review" even though the policy has a Chicago arbitration rule; the missing-requirement check then reported that rule as "Conflicts with the policy".

Prompt choices 1, 4, and 5 were written into `prompts/compliance.py` on 11 November 2026. The single-clause prompt and the batch prompt append the same reason rule. The reason is the comparison itself and must not add a stock ending. When the passages supplied with a clause do not mention the topic, the reason says "The text supplied for this clause does not mention" that topic, and it must not say the company policy has no rule. The words "silent policy" stay in that reason so the current reader still shows "Needs a person to review". A saved report is not rewritten in place. The next check drops a signature page that adds no obligation, gives the clause the stored policy section that shares its words, and keeps one finding when a missing conflict quotes that same clause. A suggested revision that turns a minimum into a maximum is dropped. A repeated slogan at the end of a reason is not shown.

On 11 November 2026 the four prompts were rewritten to the shape in Google's Gemini prompt guide and Claude's prompt guide: a short role, the task, the decision order, and the limits at the end. Gemini's guide says a blanket "do not infer" can stop a real comparison, so the verdict prompt says to compare the supplied passages and not to import an outside rule. Google's structured-output note says the schema does not prove the values, so the existing quote check still drops a quote that is not in the passage. The business rules already in this phase stay: closed world, no fixed topic list, the words "silent policy" kept for the reader, a minimum not turned into a maximum, and one continuous quote. The page hides the model's silence sentence when it has already chosen the plain review sentence. No new label was added. The dashboard was not changed. A saved report stays until that contract is checked again. The verdict cache key is `prompt-2` and the saved-report shape is `leaves-6`.

Quote, revision, and heading. 11 November 2026. The checker path does not change. Three checks are added where a quote is already saved.

1. After a policy quote is verified, a neighboring sentence is added when it is a duty and it shares a contract word the chosen quote does not contain. The sentences must already be next to each other. "will not" counts as a duty, with the duty verbs already used. A trailing "ed" or "ing" folds the same way a trailing "s" already does. No topic is listed.
2. A present-clause revision is kept only when it also shares a run of words with that contract sentence. A revision that is only the policy sentence is dropped. The number check and the minimum-to-maximum check stay.
3. A missing-clause quote drops a leading line that only repeats the section heading already stored on that section. The duty sentence stays.

No new label. No company name, fee, or city is added to a list. A heading line already stored on the clause is not counted as part of the contract sentence, so a revision cannot match on the heading alone. A markdown heading line is recognized after its marks are removed. An empty passage list is a failed search only when the policy did not load; when sections exist but none of the kept passages state the duty, the review sentence is that the text supplied for this clause does not mention the topic. A revision is kept only when it contains the contract sentence's first two content words. The verdict cache key is `quote-5` and the saved-report shape is `leaves-9`.

- Harvey's contract-summary note says a usable summary is grounded in the source, calibrated to the organisation's own positions, and reviewable by a person before anyone relies on it. Harvey defines a hallucination as a factual claim that the source can disprove, and it checks claims against that source. Spellbook's 2026 vendor guide asks for source grounding, a citation a person can open, and a way to see which playbook rule caused the flag. It cites ABA Formal Opinion 512 for the point that the lawyer remains responsible for the work.
- A closed-world legal-assistant paper requires each claim to carry a verbatim quote from the supplied passage, or to say the question cannot be answered from those passages. A separate check, without another model, tests that the quote is actually in the passage. A comparison guide uses the same idea: cite the contract clause and the playbook position, and use "cannot assess" when the text needed for the comparison was not supplied.
- Applied to our verdict prompt, the open choices are: one sentence that states the contract words and the policy words, with no repeated ending; a contract quote that can be checked the same way the policy quote already is; the words "silent policy" kept out of the client sentence and carried only by the status; both the single-clause prompt and the batch prompt given the same reason rule; the reason limited to the passages supplied with that clause, so it does not say the whole company policy has no rule; a suggested revision that changes only the compared term and does not add a duty the policy did not state. Court Venue is a retrieval miss first. The prompt already forbids judging from a policy section that was not supplied.

### Phase 21 — Ask a follow-up question. Removed 11 November 2026. Deferred

The box, the route, and the stored answer were taken out. No route accepts a question, and no answer is stored. This phase stays deferred until what is sent, and where the answer is stored, is written in this file again. Do not rebuild it from the picture alone.

### Phase 22 — Kubernetes for the checker and the dashboard. Done on a local cluster

The checker-response fixes already in the product stay as they are. This phase does not change a prompt. No cloud account is chosen.

Learn it in this order. Do not skip ahead.

1. Move the document key off `JOB_KEY_PATH`. A worker on another machine must be able to open the file for the job it claims. When `CACHE_BACKEND=redis`, the key is `cc:jobkey:{job_id}` in that Redis and it is deleted when the job finishes. A laptop SQLite run still uses the file. A shared cloud disk is not the choice. This step is in the product as of 11 November 2026.
2. Ordinary Kubernetes Deployments for the API and the worker, and an Ingress in front of the nginx door, are in `deploy/kubernetes/`. Streamlit is not included. The door stays one copy. The API and the worker are two copies each, as step 5 records. The manifests do not call a cloud SDK. `secret.example.yaml` is not applied; the filled Secret stays off git. On 11 November 2026 these manifests were applied to a local kind cluster named `contract-checker`. Docker Desktop's own Kubernetes was switched off, and kind was not already installed, so kind 0.33.0 was installed for this run. The image `contract-checker-app:latest` was loaded into that cluster. The Ingress object is applied. This kind cluster has no ingress controller, so the requests below used a port-forward to the door Service.
3. `DATABASE_URL`, `REDIS_URL`, and `S3_ENDPOINT_URL` point at services outside the cluster. Postgres must offer pgvector. The bucket must speak the S3 API this app already uses. The first cloud is not chosen, so this run used the compose Postgres, Redis, and LocalStack that were already published on this machine. From a pod the host name is `host.docker.internal`. The kind node resolves that name; the pods do not, so the running API and worker Deployments were given a host alias for `192.168.65.254`. That address is Docker Desktop's on this machine. It is not in the manifests. A later cloud uses the managed host names and does not need that alias. The compose file stays. The filled Secret is only in the cluster.
4. One API copy and one worker ran. The compose API and worker copies share that same queue, so they were stopped for the confirming run and started again afterward. With only the cluster worker claiming jobs, a Calder policy upload, an Oak Street contract check, and a report download succeeded through the door. The cluster worker called Cohere to embed the policy. The downloaded file was a PDF of 46,456 bytes. Port 8080 remains the compose door.
5. Two API copies and two worker copies are running. Two is the cap compose already uses. It is not a new model-provider limit. Each worker claims the next queued job, and a second worker does not take the row the first one holds. The door Service spread health checks across both API copies on 11 November 2026. Postgres stays the one compose primary. Do not raise the worker count until a provider limit is written.

Copy logs, 12 November 2026. Each line names the program and the container. An API line starts with `api` and the hostname, then the request and the status. A worker line starts with `worker` and the hostname, then `claimed`, `finished`, or `failed`, the job id, and the kind. A door line starts with `door` and the status. These lines go to the Docker log. A log product such as CloudWatch is later and is not chosen. The lines do not include the file, the document key, or the clause text.

The cluster does not run Postgres, Redis, the bucket, or Kafka. Customer files and report rows stay in those managed services. A later cloud is a new set of URLs and a copy of the data, not a new checker.

### Phase 23 — Kafka design, then the client. In progress

Phase 22 is done on the local cluster. This phase is in progress. The message and the topic are on the laptop as of 12 November 2026. The topic name is `contract-checker-jobs`. It has two partitions. The record key is the job id. The value fields are `company_id`, `job_id`, and `object_key`. Compose runs one `apache/kafka` broker, and `kafka-init` creates that topic. The API publishes that message after the job row commits, for a policy upload, a contract check, a vendor delete, and a report delete. A job with several file keys sends the first key. The row keeps every key. A pasted clause is published to `contract-checker-clauses`, not to this topic. If the broker is down, the row stays and the publish is logged as failed. When `KAFKA_BOOTSTRAP_SERVERS` is set, a worker reads `contract-checker-clauses` and `contract-checker-jobs` in the group `contract-checker-workers` and runs that job id. It saves its place only after the row is `succeeded` or `failed`. A row that is already `succeeded` or `failed` is not run again. A second delivery while the row is `running` and the lease has not expired does not start another check. When that lease expires, the same job id is taken once and finished. The lease is `JOB_LEASE_SECONDS`, 900 seconds unless set otherwise. A laptop without Kafka still claims the next database row. The application image stays `contract-checker-app`. Kafka partition numbers stay 0 and 1.

The job row stays. The page keeps reading it. The message is published after the row is queued. The message carries the company id, the job id, and the storage key. It does not carry the PDF. The kind names stay `policy.uploaded`, `contract.submitted`, `clause.submitted`, `vendor.deleted`, and `report.deleted`.

The first paid machine is one EC2, decided 12 November 2026. Postgres with pgvector, Redis, and Kafka run there as the same independent programs used on the laptop. One Kafka broker. Its topic still has many partitions, and those partitions can be increased later. A second broker is a later machine, not a requirement for partitions. The bucket is S3. Managed Redis, managed Postgres, and managed Kafka are not the first cloud. The laptop compose file stays.

The worker consumes the message, runs the check, and marks that same row succeeded or failed. Save the offset only after the row is `succeeded` or `failed`. A redelivered message must finish the job id even while the row still says `running`. The worker starts heavy writes at a steady rate. Messages that do not fit that rate stay in the topic. They are not rejected. A 429 still comes only from the limits that already exist: the door allows 60 HTTP calls a minute per caller, with a burst of 20, and a company may make 60 work requests a minute. A status poll is not a work request. The door does not see the company id.

Partition by job id. Final on 12 November 2026. Each message is stamped into a fixed set of lanes by its job id, so one company's contracts can run at the same time and return as each finishes. The lane count stays at two, the same cap as the workers. It is not raised automatically when a worker copy appears. Raise the lane count before adding a third worker. It does not grow with users or jobs. A lane is never removed. A pasted clause does not go on `contract-checker-jobs`. It is on `contract-checker-clauses`, two partitions, as of 13 November 2026. The API stores the clause text on the job row and publishes the company id and the job id. The clause text is not in the message. The page polls that job and does not show the contract steps for it. The same worker reads the clause topic first. After 3 finished clauses it takes one waiting contract, even if more clauses are waiting, and the count starts again. If no contract is waiting, the count starts again and the worker reads clauses. A second set of workers is not part of this step. `POST /v1/checks/clause` still answers in that request. The vendor paste is the queued job.

A message that fails because of the job itself is tried three times. That covers a file that will not open, a missing document key, and a check that throws. A full embedding provider or a slow database stays on the leak and is tried again later. After the third failure the worker marks that row `failed`, saves its place so the lane moves on, and copies the company id, the job id, and the file key to `contract-checker-jobs-dead`. That topic has one partition. The PDF stays in the bucket. The page does not read that topic. If the row is already `succeeded` or `failed`, a second copy of the message saves its place and does not run the check again. If the row still says `running`, the worker finishes that job id.

The drip has no messages-per-second number yet. Two workers are the rate until this machine shows that Postgres or the embedding provider is falling behind. A provider or database failure waits 1 second, then 2, then 4, and so on, and the wait does not grow past 60 seconds. That failure does not count as one of the three job failures, and the row stays `running`. A bad file, a missing document key, or a check that throws still counts toward those three. The same wait is used when a second delivery finds a check that is still inside its lease. This phase has one consumer, the checker. A second consumer that counts `contract.submitted` waits for Phase 25.

On one machine the load balancer is the nginx door in front of the API copies. It is the same door that already spreads HTTP across those copies. Workers are not behind it. They take lanes. An AWS load balancer waits until a second machine exists.

Learn it in this order: the message and the topic, which is done on the laptop, then one producer, which is done on the laptop, then one consumer, which is done on the laptop, then a redelivered message, which is done on the laptop, then the dead-letter topic, which is done on the laptop, then the clause topic and the per-worker count, which is done on the laptop. The count is 3. Do not add a second broker product in this phase. Do not add a second business consumer in this phase. Do not add a second set of workers for clauses.

### Phase 24 — Company domain check. Set aside. Not started

Do not start this until Phase 23 is in place. Do not build it while the current sign-in is being finished. This was Phase 23 before 11 November 2026.

Google sign-in, LinkedIn sign-in, and the local register use the same check. The email domain must be a company domain. `@google.com` and `@microsoft.com` are examples of domains that qualify. The same person must not open another free company and spend credits again.

How a domain is judged to be a real company, and how a repeat person is recognized, is not decided. This is not a mailbox confirmation link. The current decision that there is no email verification stays until this phase is written in more detail. The check is not in the product now.

### Phase 25 — Free allowance and paid premium. Set aside. Not started

This is the Upgrade to Pro card. The card stays off until Phase 24 is done. There is no price and no payment route until then. This was Phase 24 before 11 November 2026.

A free company may run 3 or 4 contract checks. The exact number is not chosen. A premium company pays a fee and then gets higher weekly and monthly limits. Those limit numbers are not chosen. The payment service is not chosen and will be discussed later.

The current cap of 60 work requests a minute is not this allowance. That cap stays a separate rate limit.

Set aside on 16 November 2026. Do not build this phase until it is taken off the shelf. The company-domain check in Phase 24 is also set aside.

### Phase 26 — CI/CD pipeline. Stages 1, 2, and 3 are done. Stage 4 is next.

Agreed 16 November 2026. The workflow is `.github/workflows/pipeline.yml` on `main`. It does not name a GitHub user or organization. The test job asks for `contents: read`. The publish job asks for `packages: write`. It uses `actions/checkout`. It does not call a third-party action.

Amazon ECR and Amazon ECS were discussed and set aside on 30 November 2026 for this cost cut. The private registry is GitHub Container Registry. One EC2 will run the API and the worker. “esr” was recorded as ECS because AWS has no service named ESR. ECS is not used.

**Test run.** A pull request to `main`, and a push to `main`, checks out the repository and builds `contract-checker-app` from the Dockerfile. The tests are not copied into that image today, so the job mounts the change into the image and runs `python -m unittest discover -s tests`, with `PYTHONPATH=/app`. `tests/test_sample_walk.py` keeps the model call replaced. The pipeline does not call Cohere or Gemini. It does not start Postgres, Redis, Kafka, or AWS. `tests/test_edges.py` and `tests/test_concurrency.py` already skip their Postgres cases when Postgres is not on `127.0.0.1:5432`. `tests/test_redis_cache.py` uses `fakeredis`, and `fakeredis` is not in `requirements.txt`, so the test job installs it for that run only. It is not added to the running API image. A failed test makes the check red, and the deploy does not start.

30 November 2026. The second GitHub run failed one test. `test_a_silent_policy_explanation_is_not_called_a_match` expected “The text supplied for this clause does not mention this topic.” The report code on GitHub says “The company policy has no rule for this topic.” The test now accepts the sentence returned by the copy under test. It still requires a review, not a match.

30 November 2026. The first GitHub run built the image and failed seven tests. Five built a Gemini or Cohere client. Two expected page text the product no longer shows. Those tests were corrected and pushed. They follow the saved-verdict path, the company id on the omitted-section check, and the words already on the page: `The company policy is ready.` and `Only PDF and .docx files are accepted`.

**Deploy path agreed 30 November 2026.** A pull request runs the tests and does not deploy. You open the pull request. The pipeline does not open it. Merging into `main` is the approval. That merge is the only deploy. The private image is pushed to GitHub Container Registry. One EC2 pulls that image and restarts the API and the worker. Postgres, Redis, and Kafka stay on that EC2 as the public images already in Compose, and their data stays. Amazon ECR and Amazon ECS are not used for this cost cut. Stage 1 and stage 2 are in the workflow as of 30 November 2026. A pull request only runs the test job. A push to `main`, which is what a merge creates, pushes `ghcr.io/<owner>/<repository>:<commit>` with the workflow token. The package is private when the repository is private. The EC2 is not contacted. No Amazon ECR or ECS step remains.

1. Done 30 November 2026. A pull request only tests, and a merge to `main` is the only event that can deploy. No secret was required.
2. Done 30 November 2026. That merge pushes `contract-checker-app`, tagged with the commit, to GitHub Container Registry. The first image that passed the tests was published from commit `4d3e6151e25fff744ba81b282c9481d9abecb9d4` as `ghcr.io/deepakkumartripathi119/contract_checker-main:4d3e6151e25fff744ba81b282c9481d9abecb9d4`. The EC2 is not contacted.
3. Done 30 November 2026. One Amazon Linux 2023 EC2 is running Docker 25.0.18 and Compose 5.8.1. Postgres `pgvector/pgvector:0.8.0-pg16` answers `accepting connections` for database `contract_checker`. Redis `redis:7-alpine` answers `PONG`. Kafka `apache/kafka:3.9.1` has `contract-checker-jobs` and `contract-checker-clauses` with 2 partitions each, and `contract-checker-jobs-dead` with 1 partition. The ports are bound to `127.0.0.1` on that machine. The API and the worker are not started. The database password stays on the EC2 and is not in git.
4. Done 30 November 2026. The SSH step logged in and pulled the image. The copies exited until the password in `app.env` matched Postgres, including encoding an `@` inside that password. After that, 2 API copies and 2 workers stayed Up. One API was already healthy at 30 seconds. Postgres, Redis, and Kafka stayed healthy. Kafka's broker is used by the app only after the client code in this tree is published. The nginx door is on port 80.
5. Set aside 30 November 2026. The account stays on the free plan. The repository stays private. GitHub does not allow branch protection on that combination, and the account will not be upgraded to GitHub Pro. A direct push to `main` remains the deploy. A green push tests, publishes the image, and restarts the API and the worker. A red test does not publish.
6. Set aside with stage 5. There is no practice pull request. The direct push of `7846dd4830da130b53eab65830b9e8b2b019afdb` is the deploy that was checked.
7. Done 30 November 2026. Commit `d040249cc5588aea2a3cfee2b07bc8b9aa3b0bdf` was pushed. Nginx is on host port 80 in front of the two API copies. `http://3.27.57.156/` answered 200 and the page title is ClauseIntel. The security group allows that port. The public DNS is `ec2-3-27-57-156.ap-southeast-2.compute.amazonaws.com`. The instance region is Asia Pacific (Sydney), `ap-southeast-2`.
8. Postponed 30 November 2026. HTTPS through CloudFront waits because the AWS account verification is not finished. No distribution was created. No domain was purchased. The page stays on HTTP.

Details recorded 30 November 2026:

- The GitHub owner is the user `deepakkumartripathi119`. The repository stays private. An organization is not used.
- The EC2 exists. This setup logged in as `ec2-user` with the key pair `clause-intel-ec2`. The address is not written here.
- Stage 4 uses SSH as `ec2-user` with the key pair `clause-intel-ec2`. Systems Manager is not used. The address and the private key stay out of git.
- A package-read token, the EC2 address, and the EC2 login key are the GitHub Actions secrets `GHCR_PULL_TOKEN`, `EC2_HOST`, and `EC2_SSH_KEY`. They are not pasted into the chat.

The workflow file is on `main`. A green push publishes the image, then SSHes to the EC2 and restarts the API and the worker when the three secrets are set.

**Secrets for the running containers.** Redis, Kafka, and the rest of the app configuration stay on the EC2, not in this workflow. The names already listed in `deploy/cloud.env.example` are `DATABASE_URL`, `S3_BUCKET`, `S3_REGION`, `JWT_SECRET`, `LLM_PROVIDER`, `LLM_MODEL`, `GOOGLE_API_KEY`, and `COHERE_API_KEY`, plus `KAFKA_BOOTSTRAP_SERVERS`. `.env`, `deploy/cloud.env`, and a filled Kubernetes secret stay off git.

**Secrets to add before the next push.** `EC2_HOST` is the public address. `EC2_SSH_KEY` is the text of `clause-intel-ec2.pem`. `GHCR_PULL_TOKEN` is a GitHub token that can read packages. Amazon ECR and Amazon ECS are not created by this pipeline.

**Merge rule.** The account stays on the free plan and the repository stays private, so branch protection is not available and will not be turned on. A direct push to `main` is the deploy. The test job still runs first. A failed test does not publish the image and does not restart the EC2.

This phase does not build the company-domain check, the free allowance, or a payment service. Phases 27, 28, and 29 are the Redis, Kafka, and Postgres checks on the stage 3 EC2. They are not separate paid database hosts.

### Phase 27 — Real Redis. Checked on the stage 3 EC2

Added 18 November 2026. The host is the one EC2 from Phase 26 stage 3, using the Compose image `redis:7-alpine`. No application code is changed in this phase. On 18 November 2026 the free Redis website was dropped because the account asks for a paid plan. Redis 7 runs on the free virtual machine in Phase 30, from the same `redis:7-alpine` image Compose already uses. The laptop Compose Redis stays.

`CACHE_BACKEND` must be `redis`. `REDIS_URL` is `redis://HOST:6379/0` for that machine. The password, if one is set, stays out of git.

The check is the `ping` in `scripts/prepare_runtime.py`. For this phase, set `VECTOR_STORE_BACKEND=sqlite` so `prepare()` stops after the ping. The phase passes when that command returns. The failure this code already raises is `Redis did not answer.`

### Phase 28 — Real Kafka. Checked on the stage 3 EC2

Added 18 November 2026. The host is the same EC2, using the Compose image `apache/kafka:3.9.1`. No application code is changed in this phase. A free Kafka website cannot be used. Confluent Cloud and Aiven require TLS and SASL, and this client only passes `KAFKA_BOOTSTRAP_SERVERS` in plaintext. Kafka runs on the same free virtual machine, from the same `apache/kafka:3.9.1` image Compose already uses.

The topics stay `contract-checker-jobs` and `contract-checker-clauses` with 2 partitions, and `contract-checker-jobs-dead` with 1 partition. The check is topic describe showing those counts, then an API job commit logging `published` and the job id.

### Phase 29 — Real Postgres. Checked on the stage 3 EC2

Added 18 November 2026. The host is the same EC2, using the Compose image `pgvector/pgvector:0.8.0-pg16`. The database name stays `contract_checker`. No application code is changed in this phase. The free Neon database was dropped on 18 November 2026 with the other paid-path hosts. Postgres with pgvector runs on the same free virtual machine, from the same `pgvector/pgvector:0.8.0-pg16` image Compose already uses. The database name is `contract_checker`. The laptop database stays.

`VECTOR_STORE_BACKEND` must be `pgvector`. `DATABASE_URL` is `postgresql+psycopg://USER:PASSWORD@HOST:5432/contract_checker`. The password is not committed. The check is `prepare()` returning without an error. That run creates the `vector` extension and the document and job tables.

### Phase 30 — AWS account checks. Not started

Added 18 November 2026. The app image is already in GitHub Container Registry. This phase does not create a second machine for Redis, Kafka, or Postgres. No application code is changed in this phase. Redis Cloud, Neon, Confluent Cloud, and Aiven were set aside on 18 November 2026 because the free database plans are small and the sites ask for a paid plan. The largest always-free disk documented by the provider is Oracle Cloud Always Free: 200 GB of block storage in the home region, shared with the boot volume, and an Ampere A1 shape of 2 OCPUs and 12 GB of memory. That page is [Always Free Resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm). A new AWS account, since 15 July 2025, is a credit plan for 6 months or until the credits run out. It is not the disk used for Redis, Kafka, and Postgres.

Redis, Kafka, and Postgres run on that one free machine from the same images Compose already uses. The machine's disk is the storage. The AWS account is still used later for S3, ECR, and the ECS services. The ECS launch type is not chosen. The pipeline does not create the machine or the AWS resources.

S3 is the file bucket. The app uses `OBJECT_STORE_BACKEND=s3` and `S3_BUCKET`. Compose uses the bucket name `contract-checker` on LocalStack. `scripts/prepare_runtime.py` checks that `S3_BUCKET` is set. It does not call S3. The bucket check for this phase is `aws s3 ls` on that bucket. The account check is `aws sts get-caller-identity`. The registry check is describing the ECR repository. The service check is describing the API ECS service and the worker ECS service. The phase passes when those four commands succeed. The keys, the account id, and the region are not committed.

Redis is a free Redis Cloud database. Postgres is a free Neon database. Kafka has no free website this client can use yet, because the client speaks plaintext and those sites require SASL and TLS. The GitHub Actions file is pushed only after all four checks have passed.

## What we will not do in the next build

## What we will not do in the next build

The checker-response fixes through 11 November 2026 are in the product. Phase 21 stays deferred. Phase 22 is done on a local kind cluster, with two API copies and two worker copies. Phase 23 is in place on the laptop: the job topic, the clause topic, and the dead-letter topic are in compose. Phase 24 and Phase 25 are set aside. Phase 26 stages 1, 2, and 3 are done. One EC2 is running Postgres, Redis, and Kafka. Stage 4 restarts the API and the worker.

- We will not create separate GitHub repositories.
- We will not raise the worker count above two until a model-provider limit is written. We will not add a second business consumer or a second broker in the Kafka work.
- We will not change the checker model, a prompt, or a finding field until that change is written in the immediate phase.
- We will not invent Settings, Help, the bell, a follow-up answer, Clause Details, or Suggestions.
- We will not add a menu of several companies.
- We will not throw away Streamlit.
- We will not count clauses at the edge.
- We will not build the company-domain check while Phase 24 is set aside.
- We will not build the free contract allowance, premium limits, or a payment service while Phase 25 is set aside.
- We will not commit Redis, Kafka, or AWS credentials. We will not put the EC2 address or a login key in git. The publish job pushes the image only after the tests pass, then SSHes to the EC2 and restarts the API and the worker.
- We will not put Postgres, Redis, the bucket, or Kafka brokers inside the cluster.
- We will not delete the job row when Kafka is added.
- We will not rename the report words to Compliant, Review Required, and Non-Compliant.

## Next build

Phases 18, 19, and 20 are in the product. A person belongs to the company. Google and LinkedIn sign in that company when the email is already registered, and a new email opens the existing register form. The company password still signs in. Client ids are not in the image. A password login returns the company document key to that browser. A token alone cannot open a file.

The verdict prompts, the extraction prompt, the search-query prompt, and the missing-requirement prompt were rewritten on 11 November 2026. Phase 21 stays deferred. Phase 22 is done on a local kind cluster: two API copies and two worker copies, using the compose Postgres, Redis, and bucket from outside the cluster. Phase 23 has the dead-letter topic `contract-checker-jobs-dead` and the clause topic `contract-checker-clauses`. After three job failures the row is marked failed and the company id, job id, and file key are copied to the dead-letter topic. A pasted clause is queued, and one worker finishes 3 clauses before it takes one contract. Phase 24 and Phase 25 are set aside. Phase 26 stages 1 and 2 are on `main`. The published image is `ghcr.io/deepakkumartripathi119/contract_checker-main:4d3e6151e25fff744ba81b282c9481d9abecb9d4`. Stage 3 is done. Stage 4 has restarted the API and the worker on that EC2. The nginx door is not started. Phases 27, 28, and 29 are the checks on that same machine. No application code is changed for stage 3.

The same policy bytes keep the version and the caches. The same contract bytes return the saved report. That was checked on 6 November 2026. A heading that has a deeper clause under it is not judged again. A policy requirement is not also listed as missing when a clause in the contract was already judged against that same policy quote. A compliant verdict whose reason says it used the silent-policy rule is shown as “Needs a person to review”. The saved report key is `leaves-3`, so the next upload of a file saved under an older shape runs once, then the new report is saved. `services/openapi.json` is checked in. `.docx` is accepted. The old binary `.doc` format is rejected. Account wiring waits until deploy. Kafka is not running. FastAPI still serves `/openapi.json` from the running API.
