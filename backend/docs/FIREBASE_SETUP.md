# Firebase Authentication Setup Guide (CRAYZME V1)

Create a **new dedicated Firebase project** for this greenfield application. Do not reuse any legacy CRAYZME Firebase project.

## 1. Create the Firebase Project

1. Open the Firebase Console (`https://console.firebase.google.com/`).
2. Click **Add project** and name it **`CRAYZME V1`**.
3. Complete project creation (Google Analytics is optional).

## 2. Register the Web Application

1. In Project Overview, click **Add app → Web (`</>`)**.
2. Register nickname **`crayzme-v1-web`**.
3. Copy the Firebase SDK config values into `frontend/.env.local`:
   - `NEXT_PUBLIC_FIREBASE_API_KEY`
   - `NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN`
   - `NEXT_PUBLIC_FIREBASE_PROJECT_ID`
   - `NEXT_PUBLIC_FIREBASE_APP_ID`
   - `NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID`
   - `NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET`

## 3. Enable Google Sign-In & Support Email

1. Navigate to **Authentication → Sign-in method**.
2. Enable **Google**.
3. Set the **Project support email** (e.g., `hey.crayzme@gmail.com`).
4. Save.

## 4. Configure Authorized Domains

1. Go to **Authentication → Settings → Authorized domains**.
2. Confirm `localhost` and `127.0.0.1` are listed for local development.
3. Add your staging/production domains when deployed.

## 5. Configure Backend Firebase Admin Credentials

1. Go to **Project Settings → Service accounts**.
2. Generate a new private key JSON file and store it **outside the Git repository** (never commit it).
3. In `backend/.env`, set:
   - `FIREBASE_PROJECT_ID=<your-project-id>`
   - `GOOGLE_APPLICATION_CREDENTIALS=<path-to-service-account.json>`
   - `AUTH_ENABLED=true`
   - `PUBLIC_REGISTRATION_ENABLED=true`
4. Keep `AUTH_EMULATOR_ENABLED=false` in production (enforced by `Settings`).
