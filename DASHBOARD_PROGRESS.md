# ClauseIntel dashboard — progress

This is the progress record for the dashboard roadmap in `DASHBOARD_IMPLEMENTATION_PLAN.md`.

A task is Verified only after the behavior has been checked, not because a file was written.

`PROJECT_PLAN.md` was not changed.

Last updated: 9 November 2026. The phase tables below were marked from the code on `main` at `39af0eb`. No application code was changed for this reading. A Verified row is a browser check from 6 November 2026 whose code is still present. It was not repeated in a browser on 9 November.

## Status key

- Not started
- In progress
- Implemented
- Tested
- Verified
- Blocked

## Repair pass — 6 November 2026

Checked against the code, then fixed one item at a time. This list is the place to resume.

| Item | Status |
| --- | --- |
| Preview shows a stored PDF on the company policy page, with its own scroll, page number, search, and zoom. A Word file still says to download it. | Verified. A three-page PDF scrolled inside the card. Search for a word on page 2 moved there and marked it. |
| The timed card shows a plain sentence. An error says “We encountered an error.” The policy index and document ids are not shown. The card is a light tint. | Verified in the browser |
| The same contract after a policy change must be checked again. | Tested |
| A refresh returns to the open page. A queued or running check is polled again. | Verified. After a reload, Refresh Check showed “Analyzing your contract” while its job was still queued. |
| A live policy PDF upload. | Verified. A numbered policy PDF finished indexing. The page said “The company policy is ready.” and the stored file was company-policy.pdf. |
| Widths 1920×1080, 1440×900, 1024×768, 768×1024, and 390×844. | Verified. No horizontal overflow. The policy heading stayed visible. At 1024 and 390 the rail kept the logo. |
| Keyboard pass of the drawer, vendor list, file input, clause dialog, and both forms. | Verified. Each visible control on sign-in, register, the sidebar, the vendor page, the policy page, Add Vendor, and the clause dialog accepted focus. The open dialog kept focus on its own fields. |
| Tests for the mode lock: the other choice is rejected before a report is stored, and only one overlapping first claim is stored. | Tested |
| Sign in with a company that is already in the database. | Verified. Repair Check signed in again and the page opened on Company policy. |
| Delete removes the vendor or report immediately and erases the files from a job-table event. A row waiting to be erased cannot be read or published again. A crash during the click rolls the database writes back. A crashed worker claims the same delete again and finishes the erase. A new upload, a finished replacement, and a policy version commit with their related rows, and a crash rolls those rows back together. | Tested |

## Left

- The policy-change cache flaw is fixed and covered by `tests.test_jobs`. A finished report is reused only for the current policy version.
- 1920, 1440, 1024, 768, and 390 were measured on 6 November 2026. None overflowed sideways.
- A numbered policy PDF finished indexing on 6 November 2026. The page said “The company policy is ready.”
- After a reload, a queued contract showed “Analyzing your contract.”
- The visible controls on sign-in, register, the sidebar, the vendor page, the policy page, and both dialogs accepted keyboard focus.
- Sign-in with Repair Check, a company already stored, opened Company policy.
- `apps/web` is the React project. It is not what port 8080 serves. `npm run dev` in `apps/web` starts it and proxies `/v1` to 8080.
- The phase tables below were revised on 9 November 2026 from the code. The "Where we are" paragraph is the 6 November session history. Where it disagrees with the phase tables, the phase tables are the status.

## Where we are

On 6 November 2026 success and error text is a card at the top right for 6 seconds. The result page has no analyzed heading. Check another is hidden on the upload screen. A closed sidebar keeps the ClauseIntel logo icon and hides the word. The saved-report row has a document icon before the file name. The report filter icon sits at the right, with a clear gap under the count cards. Its menu is smaller and translucent, with no checkboxes and no Total row. Chosen filters collect on the left as chips, and × removes one. Log out is a red-tinted icon. On 6 November 2026 dark mode uses light status tints on findings, a rounded tint on Check another, Google, and LinkedIn, and a larger sign-in logo. Browser autofill on a dark field keeps the dark fill. The company profile is a building mark, a short line, registered-detail tiles, and the sign-in form. On 6 November 2026 the theme control switches the page between light and dark and changes its icon. The avatar opens the company profile, where the sign-in email and password can change and the registration details stay fixed. Log out and Check another are tinted buttons; Check another has a refresh icon. The bell still does nothing. On 6 November 2026 the welcome line “Add a vendor from the sidebar to get started with your contract analysis.” is removed. The report keeps the five stored counts, now coloured by count, and the findings are one continuous list with a symbol for each stored label. Download and delete sit beside Check another as icons. A finished check shows a moving green Completed circle, fades, and then shows the report. The company-policy header uses the two-document picture, Welcome to ClauseIntel uses the logo colours, dialogs have an X, a stored report can be deleted, a vendor can be hidden from the sidebar, and an expired token returns to sign-in. `apps/web` is the separate React project. The three PNG files in `data/` are colour and layout reference. `DASHBOARD_IMPLEMENTATION_PLAN.md` is the record of the decisions. Visual match is one page at a time, in this order: sign-in (done), register (done), company policy (the page after sign-in), the opened-vendor welcome, sidebar, analyzing, and results. The sidebar is fixed to the screen and does not scroll. The header button still slides it closed and open. The clause dialog is centered in the main area while that panel is open. A running contract job reports `extracting`, then `analysing`, then `matching`, then `completed`. The analyzing page shows that step as a line of marks and arrows, not as separate boxes. The same contract uploaded after a policy change is checked again. See the repair pass above. There is no Vendors tab. Creating a vendor opens that vendor. Its empty page is the welcome picture: Upload Contract sends a file for that vendor, and Type Clause opens the heading and clause dialog (255 and 10,000). Company policy shows one current file, or the upload when none is stored. Delete vendor removes the vendor row in the request. The page says “Deleted.” `deleted_at` remains only so older hidden rows stay out of the list. Delete report removes only the report that vendor shows. An expired login token returns the person to the sign-in page. The company policy header uses the two-document illustration. Welcome to ClauseIntel uses the logo colors. Dialogs have an X. A numbered policy PDF finished indexing, a reload resumed a queued contract, and the visible controls accepted keyboard focus. The five widths were measured. The shell was restyled toward the reference: navy sidebar, lavender page, rounded cards, and a spinner while a check runs. On 6 November 2026 a company registered in the browser at `http://127.0.0.1:8766/`, landed on Company policy, and created a vendor named North Supply. The header showed the company name. The first login had been opening the empty-vendor welcome instead of Company policy. That jump is removed. The five viewport widths were measured. A numbered policy PDF finished indexing. The company name in the header is an icon and the name, with no white chip. On a vendor page the name is a back arrow and the name, also with no white chip. Delete controls are red icons. The hint, the replacement sentence, and the stored file sit on the tinted page rather than in stacked white cards.

## Phase 0 — Audit and roadmap

| Task | Status |
| --- | --- |
| Read the API, login, vendors, jobs, worker, and both graphs | Verified |
| Map each reference screen to a route that exists | Verified |
| Write `DASHBOARD_IMPLEMENTATION_PLAN.md` | Verified |
| Write `DASHBOARD_ARCHITECTURE_DECISIONS.md` | Verified |
| Write this progress file | Verified |
| Eight answers recorded | Verified |
| One current policy file, rename in the bucket, preview placeholder, 255 and 10,000 limits | Verified |
| Roadmap approved to start Phase 1 | Verified |

What was done: the repository was read. The client is `apps/dashboard/index.html`, served by FastAPI. Vendors, jobs, and the clause check were traced. The pictures were compared with those routes.

Files created: `DASHBOARD_IMPLEMENTATION_PLAN.md`, `DASHBOARD_PROGRESS.md`, `DASHBOARD_ARCHITECTURE_DECISIONS.md`.

Files modified: none in the application. `PROJECT_PLAN.md` was not modified.

Backend changes: none.

APIs added or modified: none.

Tests executed: none in this session. The audit did not change code.

Known limitations: the open questions in the implementation plan are unanswered.

Remaining work: approval, then Phase 1.

Next task: wait for approval of the roadmap and the open questions.

## Phase 1 — Shell

| Task | Status |
| --- | --- |
| Sidebar, top bar, welcome, and responsive shell | Verified. Widths measured 6 November 2026. Code still has the shell. |
| Company policy in the sidebar; Ask for a job omitted | Verified. The page opens on Company policy after sign-in. |
| Update `tests.test_api` labels if the markup changes | Tested. `test_dashboard_is_served_by_the_api` is in the tree. Not re-run on 9 November. |
| Browser check of the shell at the five widths | Verified. 1920, 1440, 1024, 768, and 390. |

## Phase 2 — Vendors

| Task | Status |
| --- | --- |
| Add Vendor calls `POST /v1/vendors` | Verified |
| Sidebar lists names from `GET /v1/vendors` | Verified |
| Selecting a vendor opens its workspace | Verified |
| Empty company and empty vendor states | Implemented. An opened vendor with no report uses the welcome screen. |
| Refresh keeps the selected vendor | Verified. `sessionStorage` keeps `open_view` and `vendor_id`. A queued contract resumed after reload. |

## Phase 3 — Contract or one clause

| Task | Status |
| --- | --- |
| `vendors.input_mode` and a stored clause report | Tested |
| Transaction so two first submissions cannot both win | Tested. `test_two_overlapping_first_claims_store_one_mode` |
| `POST /v1/vendors/{vendor_id}/clause` stores the result on a job row | Tested. The route is in `services/api.py` and in `services/openapi.json`. |
| Check Another keeps the current job until the new result is stored | Tested. The old report is removed only when the replacement commits. A crash during that commit keeps both. |
| Clause dialog with heading (255) and text (10,000) | Implemented. The limits are in the page and in `submit_vendor_clause`. |
| Tests for both modes, replacement, and overlap | Tested |
| Regenerate `services/openapi.json` | Tested. The path test compares the file with the app. Preview routes are in the file. |

A failed contract can be uploaded again. The mode stays `contract`, and a succeeded report is kept.

## Phase 4 — Progress

| Task | Status |
| --- | --- |
| Poll `GET /v1/jobs/{job_id}` for a contract | Verified |
| One analyzing state for `queued` and `running` | Verified. The page shows Extracting, Analysing, Matching, and Completed. |
| Report on `succeeded`, error on `failed` | Implemented. The error card says “We encountered an error.” That card was verified. |
| Refresh resumes a running contract | Verified |
| Clause wait and stored report after refresh | Implemented. A clause result is stored on the job, so a refresh can open it. The clause wait itself was not watched in the browser. |
| Do not draw the six picture stages | Verified. Four contract steps are drawn. |
| Detailed section shows the stored finding text. No bars | Implemented |
| Time card from `created_at` and `updated_at` on the job response | Implemented. `get_job` returns both. |
| Five count cards from the stored summary | Implemented |
| Overall verdict, rate, and "No Major Issues Found" | Verified — omitted |
| Download Report as a PDF from the stored result | Implemented. `GET /v1/jobs/{job_id}/report.pdf` and the download icon are in the code. The download was not clicked in the recorded browser pass. |

## Phase 5 — Sign in and register

| Task | Status |
| --- | --- |
| Sign in with `login_name` and password | Verified. An existing company, Repair Check, signed in again. |
| Register with the company profile fields and a password | Tested. `test_register_stores_the_company_details_from_the_picture` |
| Google and LinkedIn buttons, no login | Tested. The buttons are drawn. No OAuth route exists. |
| Header shows the stored company name | Verified |
| Existing login tests still pass | Tested in the tree, including a second login that replaces the first token. Not re-run on 9 November. |

## Phase 6 — Fit and polish

| Task | Status |
| --- | --- |
| 1920×1080, 1440×900, 1024×768, 768×1024, 390×844 | Verified |
| Keyboard use of the shell, list, upload, and forms | Verified. Focus was moved through the visible controls. The browser tool’s Tab key did not move focus by itself. |
| Empty, error, and loading states | Verified for the error card, the policy empty and uploaded states, and the analyzing state. |

## Phase 7 — Verification

| Task | Status |
| --- | --- |
| Unit tests for the page, login, vendors, and the mode lock | Tested. Present in `tests.test_api` and `tests.test_jobs`. Not re-run on 9 November. |
| Browser pass of the flows | Verified for the repair list at the top of this file. A full pass of every result control was not recorded. |
| API image rebuild so port 8080 serves the new page | Done on 6 November 2026, and again after the transaction changes the same day. |
| Dashboard roadmap complete enough to leave | Done. The next work is the parent plan, Phases 9 through 12. |

## Session log

### 30 November 2026 — key recovery set aside

The new-browser document-key step is set aside with Phases 21, 24, and 25. HTTPS still waits on AWS account verification. The record is in `PROJECT_PLAN.md` under Phase 20.

### 30 November 2026 — HTTPS postponed, development resumes

CloudFront waits on AWS account verification. The page stays on HTTP. The next development is a new browser opening sealed files with the company password. No email verification. The record is in `PROJECT_PLAN.md` under Phase 20.

### 30 November 2026 — HTTPS through CloudFront

A trusted certificate cannot be issued for the `amazonaws.com` name. HTTPS will be the CloudFront default certificate. No domain is purchased and AWS WAF stays off. The distribution is not created yet. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — page answers

`http://3.27.57.156/` returned 200. The title is ClauseIntel. Nginx is in front of the two API copies. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — page door written

The EC2 Compose file now starts nginx on port 80 in front of the two API copies. The pipeline copies the nginx template and starts that door. The security group still has to allow TCP 80. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — next step is the page door

The account stays on the free plan. The next step is the nginx door on the EC2 so a browser can open the page. Two API copies need that door. It is not written yet. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — stage 5 set aside

The account stays on the free plan. The repository stays private. Branch protection is not available and will not be turned on. A direct push to `main` remains the deploy. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — stage 5 needs GitHub Pro

Branch protection would stop a direct push to `main` from publishing an image. GitHub requires GitHub Pro for that setting on a private personal repository. The repository stays private. The setting is not on. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — API and workers stayed up

Encoding the `@` in the database password let the copies connect. After 30 seconds, 2 API copies and 2 workers were still Up, and one API was healthy. Postgres, Redis, and Kafka stayed healthy. The nginx door is not started. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — API copies were not in the list

`docker compose ps` on the EC2 showed Postgres, Redis, and Kafka healthy. The API and the worker were not listed. Stage 5 waits until those copies are running. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — stage 4 restart succeeded

Opening port 22 to the GitHub-hosted runners let the re-run of `7846dd4830da130b53eab65830b9e8b2b019afdb` log in and start 2 API copies and 2 workers. Postgres, Redis, and Kafka stayed up. The nginx door is not started. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — stage 4 SSH timed out

The secrets were set. The runner could not open port 22 because the security group allowed only the home address. Port 22 has to allow the GitHub-hosted runners. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — stage 4 SSH restart

The workflow, after a green push, logs in as `ec2-user`, pulls the private image, and starts 2 API copies and 2 workers. Postgres, Redis, and Kafka stay up. The secrets and `app.env` are not in git. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — stage 4 uses SSH

The pipeline will log in as `ec2-user` with the key pair `clause-intel-ec2`, pull the private image, and restart only the API and the worker. The workflow is not changed yet. The address and the private key stay out of git. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — stage 3 checks passed

One Amazon Linux 2023 EC2 is running Postgres, Redis, and Kafka. Postgres accepts connections for `contract_checker`. Redis answers `PONG`. `contract-checker-jobs` and `contract-checker-clauses` have 2 partitions. `contract-checker-jobs-dead` has 1. The API and the worker are not started. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — stage 3 is the EC2

The plan now says stages 1 and 2 are done. Stage 3 is one EC2 with Postgres, Redis, and Kafka from the Compose images. The API and the worker are not started. The pipeline does not create the machine. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — image published

The tests passed and the deploy job pushed `ghcr.io/deepakkumartripathi119/contract_checker-main:4d3e6151e25fff744ba81b282c9481d9abecb9d4`. The EC2 was not contacted. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — one remaining pipeline test

The second GitHub run failed one test. A silent policy on that copy says “The company policy has no rule for this topic.” The newer sentence is only in the uncommitted report code. The test accepts the sentence the copy under test returns. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — seven pipeline tests

The first GitHub run built the image and failed seven tests. Five built a Gemini or Cohere client. Two expected old page text. The tests now follow the checker and the page. The change is on this machine and is not pushed. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — stage 2 image push

A merge into `main` pushes `contract-checker-app`, tagged with the commit, to GitHub Container Registry. A pull request still only runs the tests. The EC2 is not contacted. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — stage 1 gate

`.github/workflows/pipeline.yml` runs tests on a pull request and on a push to `main`. The deploy job cannot run. Its condition requires a push to `main` and is held off. The ECR and ECS steps were removed. The record is in `PROJECT_PLAN.md` under Phase 26.

### 30 November 2026 — owner and machine

The GitHub owner is the user `deepakkumartripathi119`. The repository stays private. The EC2 does not exist yet. SSH or Systems Manager waits until stage 4. No workflow code was changed.

### 30 November 2026 — deploy stages

The cost-cut deploy is a private GitHub repository, GitHub Container Registry, and one EC2. A pull request only tests. A merge to `main` is the approval that deploys. Six stages are written in `PROJECT_PLAN.md` under Phase 26. No workflow code was changed. The current deploy job still targets Amazon ECR and ECS.

The real Redis is Redis 7 on the one EC2. The check is the `ping` already in `scripts/prepare_runtime.py`. No application code was changed. The EC2 does not exist yet, so the ping has not been run. The record is in `PROJECT_PLAN.md` under Phase 27.

### 18 November 2026 — real service phases

Phases 27, 28, 29, and 30 are Redis, Kafka, Postgres, and AWS. Each one is a setup guide and a check. No application code was changed. The GitHub Actions file stays on this machine until those four checks pass. The record is in `PROJECT_PLAN.md` under those phases.

### 16 November 2026 — deploy job waits on one variable

`.github/workflows/pipeline.yml` runs the tests for any owner of the repository, including an organization. A push to `main` deploys only when `DEPLOY_ENABLED` is `true`. The deploy pushes the commit to Amazon ECR and updates the API and worker ECS services. No GitHub username is written in the file. The record is in `PROJECT_PLAN.md` under Phase 26.

### 16 November 2026 — ECR and ECS recorded

The image registry is Amazon ECR. The API and the worker run as ECS services. The word “esr” is recorded as ECS. The launch type is not chosen. Postgres, Redis, and Kafka stay on the one EC2, and files stay in S3. The deploy job stays skipped. The record is in `PROJECT_PLAN.md` under Phase 26.

### 16 November 2026 — test workflow added

`.github/workflows/pipeline.yml` builds `contract-checker-app` and runs the unittest modules inside it on a pull request and on a push to `main`. The deploy job is in that file and is skipped. The image registry is GitHub Container Registry. The EC2 replace command is not chosen, so the image is not pushed and nothing is deployed. The record is in `PROJECT_PLAN.md` under Phase 26.

### 16 November 2026 — CI/CD flow written in full

The pipeline is GitHub Actions on `main`. A pull request builds `contract-checker-app`, mounts the change, and runs the existing unittest modules inside that image. The model is not called, and Postgres, Redis, Kafka, and AWS are not started for the test. A merge to `main` repeats the tests and then reaches the deploy job. The image registry is GitHub Container Registry. The command that replaces the running copies on the EC2 is not chosen, so the deploy job does not deploy. The test file was added after this note. The record is in `PROJECT_PLAN.md` under Phase 26.

### 16 November 2026 — CI/CD phase written, not built

Phase 24 and Phase 25 are set aside. Phase 26 is a GitHub Actions pipeline: tests on a pull request, and a deploy after a merge to `main`. No workflow file was added. The image registry and the command that replaces the running copies on the EC2 are not chosen. Redis, Kafka, and AWS values come later and stay out of git. The record is in `PROJECT_PLAN.md` under Phase 26.

### 13 November 2026 — clause topic

A pasted clause is stored on the job row and published to `contract-checker-clauses`. The message is the company id and the job id. The page polls that job. The same worker finishes 3 clauses, then takes one waiting contract, and the count starts again. If no contract is waiting, the count starts again. There is no second set of workers. The record is in `PROJECT_PLAN.md` under Phase 23.

### 12 November 2026 — dead-letter topic

After three failures that belong to the job, the row is marked failed and the company id, the job id, and the file key are copied to `contract-checker-jobs-dead`. A provider or database wait does not count. The page does not read that topic. The record is in `PROJECT_PLAN.md` under Phase 23.

### 12 November 2026 — exponential retry wait

A provider or database failure waits 1 second, then 2, then 4, up to 60 seconds. That wait does not count as one of the three job failures, and the row stays running. A bad file, a missing document key, or a check that throws still counts toward those three. The same wait is used when a second delivery finds a live check. The record is in `PROJECT_PLAN.md` under Phase 23.

### 12 November 2026 — a redelivered Kafka message

A second delivery of a job id does not start another check while that row is `running` and the lease has not expired. When the lease expires, that same job id is taken once and finished. The place on the topic is saved only after the row is succeeded or failed. The record is in `PROJECT_PLAN.md` under Phase 23.

### 12 November 2026 — clause topic written, not built

This note is older than the 13 November entry. The clause topic is now on the laptop, and the count is 3. The record is in `PROJECT_PLAN.md` under Phase 23.

### 12 November 2026 — one Kafka consumer

Workers with `KAFKA_BOOTSTRAP_SERVERS` read `contract-checker-jobs` in the group `contract-checker-workers`. They run the job id in the message and save their place only after the row is succeeded or failed. A finished row is not run again. A laptop without Kafka still claims the next database row. A redelivered message is not proved yet. The record is in `PROJECT_PLAN.md` under Phase 23.

### 12 November 2026 — one Kafka producer

The API publishes to `contract-checker-jobs` after a policy, contract, vendor delete, or report delete row commits. The message is the company id, the job id, and the first file key. A pasted clause is not published. A broker failure leaves the row in place. The worker still claims that row. The record is in `PROJECT_PLAN.md` under Phase 23.

### 12 November 2026 — Kafka topic, no producer yet

One broker is in Compose. The topic `contract-checker-jobs` has two partitions. A message is `company_id`, `job_id`, and `object_key`, and the record key is the job id. The API does not publish. The worker does not read. The record is in `PROJECT_PLAN.md` under Phase 23.

### 12 November 2026 — two Kafka lanes

The topic stays at two lanes, the same number as the workers. A lane is not created when a worker copy appears, and a lane is never removed. Raise the lane count before a third worker. The record is in `PROJECT_PLAN.md` under Phase 23.

### 12 November 2026 — Kafka design complete

Phase 23 design is complete and the client is not started. Lanes start at two. A job that fails because of the file, the document key, or the check is tried three times, then the row is marked failed and the company id, job id, and file key are copied to a dead-letter topic. A full provider or a slow database stays on the leak. The drip has no messages-per-second number yet. The checker is the only consumer. The record is in `PROJECT_PLAN.md` under Phase 23.

### 12 November 2026 — copy names on each log line

API lines start with `api` and the container name. Worker lines start with `worker` and the container name, and say when a job is claimed, finished, or failed. Door lines start with `door` and the status. The lines go to the Docker log. CloudWatch is not chosen. The record is in `PROJECT_PLAN.md` under Phase 22.

### 12 November 2026 — Kafka flow confirmed, not built

The confirmed path writes the file and the job row, then publishes the company id, the job id, and the file key. Lanes are stamped by job id. Extra messages stay in the topic. Kafka does not return 429. The door and the company work-request budget already do. Workers start heavy writes at a steady rate. The first paid shape is one EC2 for Postgres, Redis, and one Kafka broker, plus S3 for files. The nginx door balances API copies. Workers take lanes. No client was added. The record is in `PROJECT_PLAN.md` under Phase 23.

### 12 November 2026 — Kafka partitions by job id

Phase 23 is still not started. The partition key is final: job id, into a fixed set of lanes. Vendor checks stay independent, so any job may finish first. The lane count does not grow with users or jobs. A pasted clause stays on the request. Leaky bucket, a dead-letter queue, and further event consumers were discussed and are not decided. No client was added. The record is in `PROJECT_PLAN.md` under Phase 23.

### 11 November 2026 — two API copies and two workers

Phase 22 step 5 is done. The cluster runs two API copies and two worker copies. Two is the cap compose already uses. The door still has one copy, and it spread health checks across both API pods. Each worker claims the next queued job. Postgres stays the one compose database. The worker count stays at two until a model-provider limit is written. Phase 23 is next and is not started. The record is in `PROJECT_PLAN.md` under Phase 22.

### 11 November 2026 — one API and one worker on a local cluster

Phase 22 steps 3 and 4 ran. A local kind cluster named `contract-checker` is up. Docker Desktop's own Kubernetes was off, so kind 0.33.0 was installed for this run. The manifests in `deploy/kubernetes/` are applied. One API and one worker are running. Postgres, Redis, and the bucket stayed in compose, outside the cluster. The filled Secret is only in the cluster. This kind cluster has no ingress controller, so the check used a port-forward to the door Service. The pods needed a host alias for `host.docker.internal`; that address is not in the manifests. With the compose API and workers stopped, a Calder policy upload, an Oak Street contract check, and a PDF report download succeeded. Those compose copies were started again, so port 8080 is still the compose door. Step 5, more copies, is not started. Phase 23 stays closed. The record is in `PROJECT_PLAN.md` under Phase 22.

### 11 November 2026 — Kubernetes manifests

Phase 22 step 2 is written. `deploy/kubernetes/` holds one API, one worker, and the nginx door behind an Ingress. Postgres, Redis, the bucket, and Kafka are not in the cluster. The Secret example is not applied. Nothing has been applied to a cluster. The record is in `PROJECT_PLAN.md` under Phase 22.

### 11 November 2026 — job key in Redis

Phase 22 step 1 is in the product. When the cache is Redis, the document key for a running job is stored there and deleted when the job finishes. A laptop SQLite run still uses `JOB_KEY_PATH`. Kubernetes manifests are not started. The record is in `PROJECT_PLAN.md` under Phase 22.

### 11 November 2026 — deploy phases

Phase 22 is Kubernetes for the API, the worker, and the dashboard. Managed Postgres, Redis, and the bucket stay outside the cluster. Phase 23 is Kafka, after that, and it is its own phase. The job row stays. The company-domain check is Phase 24. The free allowance and paid premium are Phase 25. No manifest and no Kafka client were added. The diagrams are in `PROJECT_PLAN.md`.

### 11 November 2026 — quote, revision, and heading

Three checks were added on the existing path. A neighboring duty sentence is included in a verified quote when it shares a contract word the quote lacks. A present-clause revision that does not share a run of words with the contract sentence is dropped. A missing-clause quote drops a leading heading line. The Fieldwork recheck kept the same eight labels. The late-penalty quote now includes both policy sentences, and the audit quote no longer starts with the section heading. No topic list and no new label were added. The record is in `PROJECT_PLAN.md` under the immediate phase.

### 11 November 2026 — production prompts

The four prompts now use a short role, a closed task, a decision order, and the limits at the end. The words "silent policy" stay so the reader can send that clause to review, and the page no longer prints that model sentence next to the plain review sentence. No topic list and no new label were added. A saved report stays until that contract is checked again. The record is in `PROJECT_PLAN.md` under the immediate phase.

### 11 November 2026 — correct the Harborline mismatches

Court Venue is given the stored policy section that shares its words, and a second finding that quotes the same clause is not shown again. A later page with no obligation is left off the last clause. A revision that reverses a minimum into a maximum is dropped. No topic list was added. The report already on the page stays until that contract is checked again.

### 11 November 2026 — contract quote and review sentence

A contract quote is stored only when it is inside the supplied clause. A suggested revision is dropped when it introduces a number the policy quote does not contain. The review sentence says the company policy has no rule only when no stored section shares a content word with the clause. No topic list was added. The dashboard shows a contract quote the same way it shows a policy quote.

### 11 November 2026 — reason rule adopted

The verdict prompts now share one reason rule. A reason is the comparison itself, with no stock ending. If the text supplied for a clause does not mention the topic, the reason says that, and it does not say the whole policy has no rule. No new field was added. The dashboard was not changed.

### 11 November 2026 — Harborline benchmark

The old sample files were removed. Redis, the bucket, and the six database tables were cleared. A new Harborline policy and Fieldwork contract were checked with the verdict upgrade and again without it. The card counts and reader labels were the same. The reasons were worded differently. "Only partly in the contract" did not appear. Court Venue was marked for review even though the policy requires Chicago arbitration.

### 11 November 2026 — verdict thinking and reason text

The clause verdict and the missing-requirement decision now use a Gemini thinking budget of 1024. The verdict reason is instructed to name the contract term and the policy term. Three sample clauses were compared with and without that change. The dashboard was not changed. The record is in `PROJECT_PLAN.md` under the immediate phase.

### 11 November 2026 — model calls per step

The checker steps that call a model were counted from the code. No RPM or TPM figure is stored in the product.

### 11 November 2026 — a stronger model

Discussed only. A more powerful model can improve the verdict. It does not by itself change the page, because a silent-policy compliant reason is still rewritten to “Needs a person to review”, and a missing-requirement check with the model switch off never calls a model. No model was changed.

### 11 November 2026 — checker response discussion

The immediate phase is written in `PROJECT_PLAN.md`. It is a discussion of the model, the prompts, and the finding shape. No application code was changed. A chosen change is not implemented until it is written in that phase. Phase 21 stays deferred. Phase 22 stays closed while this discussion or Phase 21 is open.

### 11 November 2026 — follow-up question removed

The follow-up box, the route, and the stored answer were removed. Phase 21 stays deferred until what a question sends, and where an answer is stored, are written in `PROJECT_PLAN.md` again. Phase 22 stays closed while Phase 21 is open.

### 11 November 2026 — tracker

Phases 18 and 19 are marked done. A person is stored on the company, and Google or LinkedIn signs in only when that email is already registered. Phase 21 is the next phase and is not started. The plan does not yet say what a follow-up question sends, or where the answer is stored. Phase 22 stays closed until that is written. No application code was changed for this reading.

### 9 November 2026 — customer document secrecy

A stored policy, the policy text used for search, and the finished report are sealed for that company. The password opens the key. The login token does not. Preview and a check send the key from the browser. Delete does not need it. A company that already existed gets the key on the next password login. Google or LinkedIn on a new browser does not return the key. The checks are in `tests/test_document_secrecy.py`.

### 9 November 2026 — remaining order

Google and LinkedIn sign-in is in the product. A person is stored on the company that already registered with that email. Customer document secrecy is in the product: the file, the search text, and the report are sealed per company, and the browser holds the key. The four prompts were rewritten on 11 November 2026. The follow-up question was removed and Phase 21 stays deferred. Phase 22 is done on a local kind cluster. Two API copies and two worker copies use the compose Postgres, Redis, and bucket from outside the cluster. Phase 23 is Kafka. It is next and is not started. The company-domain check is Phase 24. The free allowance and paid premium are Phase 25. The full order is in `PROJECT_PLAN.md` under Remaining phases.

### 9 November 2026 — client gaps from the sample walk

The four client gaps from the sample walk are fixed. A zip that is not Word is rejected. A file that does not open as a PDF is rejected. A Word policy can be previewed. The downloaded report is a colour copy of the result page, including the five count cards, and it leaves out the buttons. Phase 22 and Phase 23 stay later. The record is in `PROJECT_PLAN.md` under Sample walk.

### 9 November 2026 — later account rules

No application code was changed for these rules. After the AWS deploy, Google, LinkedIn, and the local register will require a company domain, so the same person cannot open another free company and spend credits. A free company will be limited to 3 or 4 contracts, and a paid premium plan will raise the weekly and monthly limits. The payment service is not chosen.

### 9 November 2026

Read the parent plan, this file, the dashboard plan, and the routes in `services/api.py` against `main` at `39af0eb`. No application code was changed. The phase tables above were brought up to that code. Parent Phases 0 through 8, 13, 14, and 15 are in the product. Phases 9 through 12 are not started.

### 6 November 2026

Audit and the three dashboard documents. The eight answers, then the policy-file rules, were written into the plan. No application code.
