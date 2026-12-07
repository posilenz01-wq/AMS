# US-AUTH-01: Migrate to Auth0 Authentication

## 📘 User Story

As a developer, I want to replace the existing authentication mechanism with Auth0, ensuring that all credentials are managed via environment variables and that the application structure remains clean and maintainable.

## 🎯 Acceptance Criteria

- [ ] Remove all existing custom authentication logic from both frontend and backend.
- [ ] Integrate Auth0 for authentication in both frontend and backend.
- [ ] Ensure all Auth0 credentials and secrets are managed via environment variables.
- [ ] Update the project structure to reflect the removal of old authentication code.
- [ ] Provide documentation for setting up Auth0 in the Auth0 dashboard.

## 🛠️ Technical Details

### Backend (Django)

- **Remove Existing Authentication:**
  - Delete custom user models, authentication views, serializers, and URLs related to the old authentication system.
  - Remove any middleware or utilities associated with the previous authentication.

- **Integrate Auth0:**
  - Install necessary packages:
    ```bash
    pip install python-jose
    ```
  - Create a middleware to handle JWT validation using Auth0's public keys.
  - Protect views using decorators that validate the JWT.

- **Environment Variables:**
  - Store Auth0 credentials in a `.env` file:
    ```env
    AUTH0_DOMAIN=your-auth0-domain
    AUTH0_API_IDENTIFIER=your-api-identifier
    AUTH0_CLIENT_ID=your-client-id
    AUTH0_CLIENT_SECRET=your-client-secret
    ```

### Frontend (React)

- **Remove Existing Authentication:**
  - Delete custom login components, authentication context, and utilities related to the old authentication system.

- **Integrate Auth0:**
  - Install Auth0 SDK:
    ```bash
    cd frontend npm install @auth0/auth0-react
    ```
  - Wrap the application with `Auth0Provider` in `index.js` or `App.js`.
  - Use `useAuth0` hook to access authentication methods and user information.

- **Environment Variables:**
  - Store Auth0 credentials in a `.env` file:
    ```env
    REACT_APP_AUTH0_DOMAIN=your-auth0-domain
    REACT_APP_AUTH0_CLIENT_ID=your-client-id
    REACT_APP_AUTH0_AUDIENCE=your-api-identifier
    ```

## 📁 Folder Structure Changes

- **Removed:**
  - `backend/auth/`
  - `frontend/src/auth/`

- **Added:**
  - `backend/middleware/auth0.py` – Middleware for JWT validation.
  - `frontend/src/components/Auth0ProviderWithHistory.js` – Auth0 provider setup.

## 📄 Documentation

- **Auth0 Dashboard Setup:**
  1. Log in to [Auth0 Dashboard](https://manage.auth0.com/).
  2. Navigate to Applications > Applications.
  3. Create a new application and choose "Single Page Application".
  4. Set the callback URL to `http://localhost:3000`.
  5. Set the logout URL to `http://localhost:3000`.
  6. Save the client ID and domain for use in environment variables.

## 🔄 Refresh Token Rotation

- Enable refresh token rotation in the Auth0 dashboard:
  1. Go to Applications > Applications.
  2. Select your application.
  3. Navigate to the "Settings" tab.
  4. Scroll down to "Advanced Settings" and click on "OAuth".
  5. Enable "Refresh Token Rotation".
  6. Save changes.

## ✅ Tasks

- [ ] Remove old authentication code from backend and frontend.
- [ ] Integrate Auth0 in backend with JWT validation.
- [ ] Integrate Auth0 in frontend using Auth0 React SDK.
- [ ] Store all credentials in environment variables.
- [ ] Update documentation with Auth0 setup instructions.
