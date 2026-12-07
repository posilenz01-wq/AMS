# Auth0 Setup Guide

This guide provides instructions for setting up Auth0 authentication for the Asset Management System.

## 1. Create an Auth0 Account

If you don't already have an Auth0 account, sign up at [Auth0](https://auth0.com/).

## 2. Create a New Tenant

1. After logging in, create a new tenant (organization) for this application.
2. Choose a region close to your users.

## 3. Create an API

1. Navigate to **APIs** in the sidebar.
2. Click **Create API**.
3. Enter the following details:
   - **Name**: Asset Management System API
   - **Identifier**: https://api.assetmanagement.com (or your preferred identifier)
   - **Signing Algorithm**: RS256
4. Click **Create**.
5. Note the API Identifier (audience) for later use.

## 4. Create a Single Page Application

1. Navigate to **Applications** in the sidebar.
2. Click **Create Application**.
3. Enter a name for your application (e.g., "Asset Management System").
4. Select **Single Page Web Applications**.
5. Click **Create**.
6. In the application settings:
   - Set **Allowed Callback URLs**: `http://localhost:3000, https://your-production-domain.com`
   - Set **Allowed Logout URLs**: `http://localhost:3000, https://your-production-domain.com`
   - Set **Allowed Web Origins**: `http://localhost:3000, https://your-production-domain.com`
7. Click **Save Changes**.
8. Note the Domain and Client ID for later use.

## 5. Configure Environment Variables

### Backend (.env_docker)

```
# IMPORTANT: Replace these placeholder values with your actual Auth0 credentials
AUTH0_DOMAIN=your-actual-tenant.auth0.com
AUTH0_API_IDENTIFIER=your-actual-api-identifier
AUTH0_CLIENT_ID=your-actual-client-id
AUTH0_CLIENT_SECRET=your-actual-client-secret
```

Note: The backend uses `.env_docker` for environment variables in Docker environments.

### Frontend (.env_docker)

```
# IMPORTANT: Replace these placeholder values with your actual Auth0 credentials
VITE_AUTH0_DOMAIN=your-actual-tenant.auth0.com
VITE_AUTH0_CLIENT_ID=your-actual-client-id
VITE_AUTH0_AUDIENCE=your-actual-api-identifier
VITE_API_BASE_URL=http://backend:8000/api
```

Note: The frontend also uses `.env_docker` for environment variables in Docker environments.

### Important Note About Placeholder Values

The current implementation uses placeholder values in the `.env_docker` files. If you try to use the application without replacing these placeholders with actual Auth0 credentials, you will see an error like:

```
https://your-auth0-domain.auth0.com/authorize?client_id=your-client-id&scope=openid+profile+email...
```

This is expected behavior. You must create an Auth0 account, set up an application and API as described above, and then replace the placeholder values in the `.env_docker` files with your actual Auth0 credentials.

## 6. Configure Refresh Token Rotation

1. Go to **Applications** > Your Application.
2. Navigate to the **Settings** tab.
3. Scroll down to **Advanced Settings** and click on **OAuth**.
4. Enable **Refresh Token Rotation**.
5. Set **Rotation**: Enabled
6. Set **Expiration Type**: Absolute
7. Set **Token Lifetime**: 30 days
8. Click **Save Changes**.

## 7. Create Roles (Optional)

1. Navigate to **User Management** > **Roles**.
2. Create roles such as "admin", "user", etc.
3. Assign permissions to these roles.

## 8. Configure Rules for Role Assignment (Optional)

1. Navigate to **Auth Pipeline** > **Rules**.
2. Click **Create Rule**.
3. Select **Set roles to a user**.
4. Modify the script to assign roles based on your criteria.
5. Click **Save Changes**.

## 9. Test the Authentication

1. Start your application.
2. Try to log in using Auth0.
3. Verify that you can access protected resources.
4. Test the logout functionality.

## Troubleshooting

- Check browser console for errors.
- Verify environment variables are correctly set.
- Ensure callback URLs are correctly configured in Auth0.
- Check network requests to identify authentication issues.