# Deploying LiRa

## Important Note About Netlify
Per the PRD, **LiRa is 100% Java 21 + Spring Boot + Thymeleaf** (no React/Vue/Node.js).  
Netlify only hosts static assets and JavaScript/Go serverless functions — it **cannot run a Java JVM**.

To use Netlify as your public domain/CDN in front of LiRa, deploy the Java backend using the included [`Dockerfile`](Dockerfile) and point [`netlify-deploy/netlify.toml`](netlify-deploy/netlify.toml) to it:

## Step 1: Deploy the Java Backend (Render / Railway / Cloud Run)
1. Push this repository to GitHub (`.env` is gitignored and will not be pushed).
2. Create a new **Web Service** from the repo using **Docker** ([`Dockerfile`](Dockerfile)).
3. Add these environment variables in the host's dashboard:
   - `SPRING_PROFILES_ACTIVE=supabase`
   - `SUPABASE_DB_URL`
   - `SUPABASE_DB_USER`
   - `SUPABASE_DB_PASSWORD`
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `SUPABASE_STORAGE_BUCKET=lira-private-documents`
   - `GEMINI_API_KEY`
   - `GEMINI_MODEL=gemini-2.5-flash`
4. Deploy and copy your live backend URL (e.g., `https://lira-app.onrender.com`).

## Step 2: Upload `netlify-deploy/` to Netlify
1. Open [`netlify-deploy/netlify.toml`](netlify-deploy/netlify.toml) and replace `https://YOUR-LIRA-JAVA-BACKEND.onrender.com` with your live Java backend URL.
2. Drag and drop the **`netlify-deploy/`** folder into Netlify Drop (or connect it in Netlify).
3. Netlify will proxy all traffic (`/*`) to your live Java Spring Boot backend with security headers applied.
