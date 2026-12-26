# SpendFlow Enterprise — Local MVP (v4)

This project contains the approved SpendFlow dark/light enterprise dashboard,
role-specific workspaces, vendor marketplace and interactive swimlane diagrams.
The local edition adds a Python HTTP server and SQLite storage for the business demo.

## 1. Quick start on Windows

### Option A — easiest

1. Extract the **entire ZIP** to your computer (do not run files directly inside the ZIP).
2. Open the extracted `spendflow-enterprise-local` folder.
3. Double-click `START_SPENDFLOW.bat`.
4. Your default browser opens the dashboard at **http://127.0.0.1:8080/**.
5. Keep the command window open while using the application.

Python 3.10 or later must already be installed. Python 3.13 is supported by
the standard-library implementation. If Windows opens a Python Store prompt,
use the PowerShell option below and check `py -3 --version`.

### Option B — Windows PowerShell

The examples assume you extracted the ZIP into `D:\application`.

```powershell
cd "D:\application\spendflow-enterprise-local"
python --version
Get-ChildItem app.py
python app.py
```

If `python` is not available, use `py -3 --version` and `py -3 app.py` instead.
The launcher prints the actual dashboard URL and database path. Open the URL in
Chrome or Edge. Press **Ctrl+C** in the terminal to stop the server.

**No Docker, Node.js, npm, pip installation, API keys, cloud services, or network
connection is needed to run this local demo.** The Python standard library
contains the HTTP and SQLite components. Node.js is needed only for an optional
developer verification script.

### Expected first-run output

```text
SpendFlow Enterprise — Local MVP
Dashboard : http://127.0.0.1:8080/
Database  : D:\application\spendflow-enterprise-local\data\spendflow.db
Press Ctrl+C to stop. Keep this terminal open.
```

The application automatically generates the database. Example records appear
on the first startup of the browser workspace, and the header should show
**Saved locally** when they are stored. Nothing needs to be imported manually.

## 2. Run the full user journey

Switch roles using the dropdown in the top-right corner. All four role previews
share a single demo database; no separate logins are required.

| Step | Role | Screen | What to do |
|---|---|---|---|
| 1 | Buyer | Dashboard | Select **Create requirement**, enter an item, quantity, budget, future deadline and specifications; publish. |
| 2 | Vendor | Opportunities | Open the new requirement, choose **Submit quotation**, enter the unit price and delivery days, then submit. |
| 3 | Buyer | Vendor quotations | Open that requirement and **Select offer**. The requirement moves to award approval. |
| 4 | Administrator | Approvals | Review the supplier award and choose **Approve & issue order**. |
| 5 | Buyer | Purchase orders / Deliveries | Open the new PO and **Confirm full delivery**. |
| 6 | Vendor | My orders | Open delivered order and **Submit invoice**. Use the exact order total for the matching path. |
| 7 | Finance | Approvals → Invoices | Open the invoice and choose **Approve invoice** (or Reject). |
| 8 | Finance | Invoice | Choose **Record payment**, enter a fictional reference and save. |
| 9 | Administrator | Dashboard / Reports / Activity history | Review updated status counts and the recorded actions. |

Try creating one fresh requirement rather than choosing an existing example that
already has quotations or a purchase order. On the invoice form, a different
invoice amount produces a matching exception instead of an approval-ready invoice.

### Swimlanes

Choose **How it works** in the sidebar to open the original interactive process
maps. They contain the activity details, inputs, decisions, and exception paths.
The module directory and guide-only modules remain accessible.

## 3. Project structure

```text
spendflow-enterprise-local/
├── app.py                       # Python entry point
├── START_SPENDFLOW.bat          # One-click Windows launcher
├── requirements.txt            # No external packages required
├── README.md                    # This guide
├── .gitignore
├── dist/
│   ├── index.html               # Page shell and navigation
│   ├── app.js                   # Original process explorer and swimlanes
│   ├── enterprise.js            # Role dashboards and demo workflow logic
│   ├── local.js                 # Bootstraps the UI; saves/loads local API
│   ├── enterprise.css           # Enterprise dashboard visual styling
│   └── violet.css               # Original theme styles
├── spendflow/
│   ├── __init__.py
│   ├── server.py                # Local HTTP server, static files, REST API
│   └── database.py              # SQLite repository and revision validation
├── tests/
│   ├── test_api.py              # Standard-library API verification
│   └── workflow.test.cjs        # Optional UI logic + real SQLite API test
└── data/
    └── spendflow.db             # Created automatically at runtime
```

The dashboard layout and visual system are derived directly from the approved
v4 source. Local-specific changes include the persistence indicator, updated
navigation links from process activities, and the database connection.

### Architecture

```text
Browser (HTML + CSS + vanilla JavaScript)
              |
         local.js
              |   GET / PUT (JSON)
              v
Python loopback HTTP server  [127.0.0.1:8080]
              |
     SQLite workspace repository
              |
       data/spendflow.db
```

The database stores the entire versioned demo workspace as a JSON document.
The original business transitions remain in the browser; this is deliberately
a small local MVP architecture rather than a production multi-user system.
A stale browser tab cannot silently overwrite a newer saved revision.

**REST interface**

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Load dashboard |
| GET | `/api/health` | Server health and storage mode |
| GET | `/api/workspace` | Load current workspace and revision |
| PUT | `/api/workspace` | Save a workspace snapshot with its current revision |

The server binds to loopback and serves only known frontend assets. The API
rejects stale revisions, invalid snapshot formats and foreign browser origins.
Do not expose it to the public internet or store confidential information in it.

## 4. What works in the local MVP

- Four role previews: Administrator, Buyer, Vendor, Finance.
- Operational dashboards, task timeline, requirements, approvals and marketplace.
- Publish requirements and submit/select supplier quotations.
- Approve or reject awards, issue order, confirm full delivery.
- Submit supplier invoice, demonstrate amount matching/exception, approve/reject.
- Record fictional external payment references; audit activity and report counts.
- Persistent business demo records in SQLite, with saved-state feedback.
- Search, theme preference, walkthrough marks and three interactive swimlanes.
- Original module directory including supporting areas.

**Scope boundary:** role switching is not real authentication or authorization.
The demo does not perform bank transfers, send supplier invitations, connect
to an ERP, verify GST, or enforce production procurement policies. Contracts,
budgets, purchase requests, expenses, documents and detailed supplier
qualification workflows are represented in the guide, not complete operational
CRUD modules. Workspace records are persisted in SQLite but business transitions
are currently client-side. The database is a single local workspace, not a
multi-tenant server. No production or real financial data should be entered.

## 5. Data persistence and reset

- Save status appears in the header. **Saved locally** means the local API
  accepted the update. Do not close the browser while it says Saving.
- Close the application and start it again using the same database path to
  resume the previous business records.
- Theme, role and activity review marks remain browser preferences.
- To restore the fictional examples, use **Settings → Reset demonstration**.
  Confirming replaces all local demo records (not your browser preferences).
- For a new clean workspace without overwriting existing records, stop the server and run:

  ```powershell
  python app.py --db ".\data\new-demo.db"
  ```

- For a backup, first stop the server and copy `data\spendflow.db` to a safe
  folder. Restart the server with `--db` pointing to the copy if needed.
- This version does not automatically migrate data from older SpendFlow ZIPs or
  the hosted demo. Keep any older databases separately.

## 6. Troubleshooting

| Problem | Fix |
|---|---|
| `docker : The term 'docker' is not recognized` | Docker is unnecessary. Run `python app.py`. |
| `can't open file ... app.py: [Errno 2]` | The terminal is in the wrong directory. Use `Get-ChildItem` and `Get-ChildItem -Recurse -Filter app.py` to find the actual project root, then `cd` into it. Extract all files first. |
| `python is not recognized` | Try `py -3 --version`. Otherwise install Python 3.10+ and ensure it is on PATH. |
| Port 8080 already in use | Run `python app.py --port 8081`; open `http://127.0.0.1:8081/`. |
| Browser cannot connect | Keep the Python terminal open, use its printed URL, and check `/api/health`. |
| Changes not saved | Check that the server is still running and click **Retry save**. If another tab changed the database, use **Reload latest** only after deciding whether to discard unsaved edits in this tab. |
| Blank screen after old version | Use Ctrl+F5 and the exact address printed by the launcher. |

## 7. Developer verification

From the project directory, run the standard-library tests:

```powershell
python -m unittest discover -s tests -v
```

Optional (Node.js 18+ needed for this test only):

```powershell
node --check dist/app.js
node --check dist/enterprise.js
node --check dist/local.js
node tests/workflow.test.cjs
```

The API tests cover serving required assets, persistence across server restart,
stale write handling, malformed documents, origin checks and blocked access to
nonpublic files. The workflow test runs a real temporary SQLite HTTP API and
executes 15 workspace routes and purchase-to-payment UI logic using a DOM stub.
The source was verified on Linux with Python 3.12 and Node 24; the provided
Windows commands and launcher have not been executed on your PC.

## 8. Recommended next implementation stage

For a genuine enterprise pilot, retain this frontend and replace the snapshot
API with server-side domain services, normalized tables, validated workflow
state transitions and migration scripts. Add real login and role-based access,
supplier onboarding, document attachments, approval policies, invoice/GRN/PO
matching, ERP integration, monitoring, audit integrity, and deployment controls.
