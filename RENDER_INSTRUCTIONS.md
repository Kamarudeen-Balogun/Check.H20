# Deploying Watercheck.tech to Render

Your application has been fully upgraded to use a professional database (PostgreSQL via SQLAlchemy) and secure password hashing (PBKDF2 via Werkzeug), meeting all requirements for a robust production deployment.

## Step 1: Push to GitHub
Commit all the changes made in this directory and push them to your GitHub repository.

## Step 2: Create a PostgreSQL Database on Render
1. Go to your Render Dashboard.
2. Click **New +** > **PostgreSQL**.
3. Name it (e.g., `watercheck-db`) and create the database.
4. Once created, copy the **Internal Database URL** (it should look something like `postgres://...`).

## Step 3: Configure the Web Service on Render
1. If you haven't already, create a new **Web Service** on Render hooked up to your GitHub repository.
2. **Build Command**: `pip install -r requirements.txt`
3. **Start Command**: `gunicorn app:app`
4. Expand the **Environment Variables** section and add the following:
   - `DATABASE_URL` : Paste the Internal Database URL from Step 2.
   - `SECRET_KEY` : Add a long, random string (e.g., `wq-suite-secret-key-prod-2026`).
   - `PYTHON_VERSION` : `3.12.0` (or whatever your local version is).

## Step 4: First Time Database Setup
When the app first deploys, the database will be empty.
You can either run the `migrate.py` script once on Render using the Shell, or you can register a new admin account:
1. Since we updated the security, it's best to register a fresh account on the live site.
2. Go to `https://watercheck.tech/register`.
3. Register your new owner account.
4. If you need to upgrade that user to an admin, you can open the Render Shell for your Web Service and run:
   ```bash
   python -c "from app import app; from models import db, User; app.app_context().push(); u = User.query.first(); u.role = 'admin'; db.session.commit()"
   ```
5. You can now log into the Owner panel at `/owner-login` or by pressing `Ctrl+Shift+A` (or 5 taps on the logo).

Your data is now safe from episodic container restarts, your passwords are encrypted properly, users have personal scoped records with CSV export & delete functionality, and password resets are ready!

## Step 5: (Optional) Testing with Live Data Locally
If you prefer the "Firebase" experience where testing your local app reads and writes to the live production database instead of the local SQLite file:
1. In this project folder, create a file named `.env`.
2. Find the **External Database URL** on your Render PostgreSQL dashboard.
3. Add this line to the `.env` file:
   ```env
   DATABASE_URL=your_external_render_postgres_url_here
   ```
4. Restart your local app. It will securely connect to your online production database! 
*(Note: Your `.gitignore` is already configured to completely ignore `.env` and `*.db` files, ensuring your secrets and local users are NEVER accidentally pushed to GitHub).*
