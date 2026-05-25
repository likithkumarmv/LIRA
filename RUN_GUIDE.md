# LIRA Running Guide

This guide describes how to run LIRA (Disaster Response Coordination Platform) completely from scratch on Windows.

---

## Step 1: Run Database Migrations in Supabase

Before running the backend, we must create the necessary tables in your Supabase database. You should run the migrations directly via the Supabase Web Dashboard.

1. Open your browser and log in to your **Supabase Dashboard**:
   https://supabase.com/dashboard/project/wbubtyyjdlktubdhlrqc
2. Click on the **SQL Editor** icon in the left-hand sidebar menu (it looks like a `SQL` sheet symbol).
3. Click on **New query** (top left of the SQL editor screen).
4. Run each migration file in order:

### Migration 1: Initial Schema
* File path: [001_initial_schema.sql](file:///c:/Users/aimne/lira/supabase/migrations/001_initial_schema.sql)
* Copy the entire contents of that file, paste it into the query editor, and click **Run** (or press `Ctrl + Enter`).
* Ensure it says **"Success. No rows returned."**

### Migration 2: Volunteer System
* File path: [002_volunteers.sql](file:///c:/Users/aimne/lira/supabase/migrations/002_volunteers.sql)
* Click **New query**, copy the entire contents of this file, paste it in, and click **Run**.
* Ensure it says **"Success. No rows returned."**

### Migration 3: Citizen Feedback
* File path: [003_citizen_feedback.sql](file:///c:/Users/aimne/lira/supabase/migrations/003_citizen_feedback.sql)
* Click **New query**, copy the entire contents of this file, paste it in, and click **Run**.
* Ensure it says **"Success. No rows returned."**

### Migration 4: User Roles
* File path: [004_user_roles.sql](file:///c:/Users/aimne/lira/supabase/migrations/004_user_roles.sql)
* Click **New query**, copy the entire contents of this file, paste it in, and click **Run**.
* Ensure it says **"Success. No rows returned."**

---

## Step 2: Start the Backend Server (Terminal 1)

Open a **new terminal window** (e.g. PowerShell or Command Prompt) and run the following commands sequentially:

```powershell
# 1. Navigate to the backend directory (use the exact path)
cd C:\Users\aimne\lira\backend

# 2. Activate the python virtual environment
.\venv\Scripts\Activate

# 3. Seed the database with sample live incidents and logs
python demo_seed.py

# 4. Start the FastAPI backend server
uvicorn main:app --reload --port 8000
```

You should see a message saying:
`INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)`

Leave this terminal window running.

---

## Step 3: Start the Frontend App (Terminal 2)

Open a **second new terminal window** (PowerShell or Command Prompt) and run the following commands sequentially:

```powershell
# 1. Navigate to the frontend directory
cd C:\Users\aimne\lira\frontend

# 2. Run the Next.js development server
npm run dev
```

You should see a message saying:
`Ready in 1.2s - http://localhost:3000`

Leave this terminal window running.

---

## Step 4: Open LIRA in Your Browser

Once both services are running, open your web browser and navigate to:
* **Interactive Operator Dashboard**: [http://localhost:3000/dashboard](http://localhost:3000/dashboard)
* **Field Responder Panel**: [http://localhost:3000/field](http://localhost:3000/field)
* **Backend API Docs (Swagger)**: [http://localhost:8000/docs](http://localhost:8000/docs)

*Note: In the dashboard, you can trigger the **Level 9 Cyclone Demo** directly using the green button in the top header.*
