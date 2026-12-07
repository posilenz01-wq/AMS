import { useEffect, useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  CircularProgress,
  TextField,
  Button,
  InputAdornment,
  IconButton,
  Alert,
  Paper
} from '@mui/material';
import { Visibility, VisibilityOff } from '@mui/icons-material';
import UserEmailDisplay from './UserEmailDisplay';
import OrganizationNameDisplay from './OrganizationNameDisplay';
import PasswordStrengthIndicator from './PasswordStrengthIndicator';
import {
  validateInvitation,
  setupPassword,
  validatePassword,
  ValidationResult
} from '../../services/invitationService';
import { getErrorMessage } from '../../utils/errorUtils';
import { STORAGE_KEYS } from '../../utils/storageKeys';

// Component states
enum InvitationState {
  LOADING = 'loading',
  VALIDATING = 'validating',
  FORM = 'form',
  SUBMITTING = 'submitting',
  SUCCESS = 'success',
  ERROR = 'error'
}

// Error types
enum ErrorType {
  INVALID = 'invalid',
  EXPIRED = 'expired',
  ALREADY_USED = 'already_used',
  RATE_LIMITED = 'rate_limited',
  UNKNOWN = 'unknown'
}

const InvitationHandler = () => {
  const navigate = useNavigate();
  
  // State management
  const [state, setState] = useState<InvitationState>(InvitationState.LOADING);
  const [errorType, setErrorType] = useState<ErrorType>(ErrorType.UNKNOWN);
  const [errorMessage, setErrorMessage] = useState<string>('');
  
  // Form data
  const [userEmail, setUserEmail] = useState<string>('');
  const [orgName, setOrgName] = useState<string>('');
  const [tempToken, setTempToken] = useState<string>('');
  const [password, setPassword] = useState<string>('');
  const [confirmPassword, setConfirmPassword] = useState<string>('');
  const [showPassword, setShowPassword] = useState<boolean>(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState<boolean>(false);
  const [validationResult, setValidationResult] = useState<ValidationResult>({
    length: false,
    uppercase: false,
    lowercase: false,
    number: false,
    special: false,
    isValid: false
  });
  
  // Form errors
  const [passwordError, setPasswordError] = useState<string>('');
  const [confirmPasswordError, setConfirmPasswordError] = useState<string>('');
  
  // Guard against double invocation in React StrictMode
  const hasValidatedRef = useRef(false);
  
  // Extract and validate invitation parameters
  useEffect(() => {
    const validateInvitationParams = async () => {
      // Prevent double invocation in React StrictMode
      if (hasValidatedRef.current) return;
      hasValidatedRef.current = true;
      
      const params = new URLSearchParams(window.location.search);
      const invitation = params.get('invitation');
      const organization = params.get('organization');
      
      if (!invitation || !organization) {
        setState(InvitationState.ERROR);
        setErrorType(ErrorType.INVALID);
        setErrorMessage('Invalid invitation link. Please check your email and try again.');
        // Clear processing_invitation flag on error
        localStorage.removeItem(STORAGE_KEYS.PROCESSING_INVITATION);
        return;
      }
      
      setState(InvitationState.VALIDATING);
      
      try {
        // Call API to validate invitation
        const response = await validateInvitation({
          invitation,
          organization
        });
        
        // Store data from response
        setUserEmail(response.userEmail);
        setOrgName(response.orgName);
        setTempToken(response.tempToken);
        setState(InvitationState.FORM);
        
      } catch (error) {
        setState(InvitationState.ERROR);
        const errorMsg = getErrorMessage(error);
        setErrorMessage(errorMsg);
        
        // Determine error type
        if (errorMsg.includes('expired')) {
          setErrorType(ErrorType.EXPIRED);
        } else if (errorMsg.includes('already used') || errorMsg.includes('already been used')) {
          setErrorType(ErrorType.ALREADY_USED);
        } else if (errorMsg.includes('rate limit') || errorMsg.includes('too many')) {
          setErrorType(ErrorType.RATE_LIMITED);
        } else {
          setErrorType(ErrorType.UNKNOWN);
        }
        
        // Clear processing_invitation flag on error
        localStorage.removeItem(STORAGE_KEYS.PROCESSING_INVITATION);
      }
    };
    
    validateInvitationParams();
    
    // Cleanup function to remove the flag when component unmounts
    return () => {
      localStorage.removeItem(STORAGE_KEYS.PROCESSING_INVITATION);
    };
  }, []);
  
  // Validate password on change
  useEffect(() => {
    if (password) {
      const result = validatePassword(password);
      setValidationResult(result);
      
      if (!result.isValid) {
        setPasswordError('Password does not meet all requirements');
      } else {
        setPasswordError('');
      }
    } else {
      setPasswordError('');
      setValidationResult({
        length: false,
        uppercase: false,
        lowercase: false,
        number: false,
        special: false,
        isValid: false
      });
    }
  }, [password]);
  
  // Validate confirm password on change
  useEffect(() => {
    if (confirmPassword && password !== confirmPassword) {
      setConfirmPasswordError('Passwords do not match');
    } else {
      setConfirmPasswordError('');
    }
  }, [confirmPassword, password]);
  
  // Toggle password visibility
  const handleTogglePasswordVisibility = () => {
    setShowPassword(!showPassword);
  };
  
  // Toggle confirm password visibility
  const handleToggleConfirmPasswordVisibility = () => {
    setShowConfirmPassword(!showConfirmPassword);
  };
  
  // Form validation
  const isFormValid = (): boolean => {
    return (
      validationResult.isValid &&
      password === confirmPassword &&
      password.length > 0 &&
      confirmPassword.length > 0
    );
  };
  
  // Handle form submission
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!isFormValid()) {
      return;
    }
    
    setState(InvitationState.SUBMITTING);
    
    try {
      await setupPassword({
        password,
        tempToken
      });
      
      setState(InvitationState.SUCCESS);
      
      // Don't store the setup-password token: it is not an Auth0 token (no `sub`), and
      // a stored token is sent to /users/auth0/me/ after login, which then fails with 400
      // on every retry. Clear any leftover token so the new user starts a clean login.
      localStorage.removeItem(STORAGE_KEYS.ACCESS_TOKEN);
      localStorage.removeItem(STORAGE_KEYS.TOKEN_EXPIRES_AT);
      
      // Clear the processing_invitation flag
      localStorage.removeItem(STORAGE_KEYS.PROCESSING_INVITATION);
      
      // Redirect to Auth0 login after delay
      setTimeout(() => {
        const AUTH0_DOMAIN = import.meta.env.VITE_AUTH0_DOMAIN;
        const AUTH0_CLIENT_ID = import.meta.env.VITE_AUTH0_CLIENT_ID;
        const AUTH0_AUDIENCE = import.meta.env.VITE_AUTH0_AUDIENCE;
        const redirectUri = window.location.origin;
        
        const auth0LoginUrl = `https://${AUTH0_DOMAIN}/authorize?` +
          `client_id=${encodeURIComponent(AUTH0_CLIENT_ID)}` +
          `&audience=${encodeURIComponent(AUTH0_AUDIENCE)}` +
          `&response_type=code` +
          `&scope=openid%20profile%20email` +
          `&redirect_uri=${encodeURIComponent(redirectUri)}`;
          
        window.location.href = auth0LoginUrl;
      }, 3000);
      
    } catch (error) {
      setState(InvitationState.ERROR);
      const errorMsg = getErrorMessage(error);
      setErrorMessage(errorMsg);
      
      // Determine error type
      if (errorMsg.includes('expired')) {
        setErrorType(ErrorType.EXPIRED);
      } else if (errorMsg.includes('already used')) {
        setErrorType(ErrorType.ALREADY_USED);
      } else if (errorMsg.includes('rate limit') || errorMsg.includes('too many')) {
        setErrorType(ErrorType.RATE_LIMITED);
      } else {
        setErrorType(ErrorType.UNKNOWN);
      }
      
      // Clear the processing_invitation flag on error
      localStorage.removeItem(STORAGE_KEYS.PROCESSING_INVITATION);
    }
  };
  
  // Render loading state
  if (state === InvitationState.LOADING || state === InvitationState.VALIDATING) {
    return (
      <Box
        sx={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          p: 3
        }}
      >
        <CircularProgress size={40} sx={{ mb: 2 }} />
        <Typography variant="h6">
          {state === InvitationState.LOADING
            ? 'Processing invitation...'
            : 'Validating your invitation...'}
        </Typography>
      </Box>
    );
  }
  
  // Render error state
  if (state === InvitationState.ERROR) {
    return (
      <Box
        sx={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          p: 3
        }}
      >
        <Alert
          severity="error"
          sx={{
            width: '100%',
            mb: 3,
            '& .MuiAlert-message': {
              width: '100%'
            }
          }}
        >
          <Typography variant="h6" component="div" sx={{ mb: 1 }}>
            {errorType === ErrorType.EXPIRED && 'Invitation Expired'}
            {errorType === ErrorType.ALREADY_USED && 'Invitation Already Used'}
            {errorType === ErrorType.INVALID && 'Invalid Invitation'}
            {errorType === ErrorType.RATE_LIMITED && 'Too Many Attempts'}
            {errorType === ErrorType.UNKNOWN && 'Error Processing Invitation'}
          </Typography>
          <Typography variant="body2">
            {errorMessage || 'An error occurred while processing your invitation. Please try again later.'}
          </Typography>
        </Alert>
        
        <Button
          variant="contained"
          color="primary"
          onClick={() => {
            // Redirect to Auth0 login on error too
            const AUTH0_DOMAIN = import.meta.env.VITE_AUTH0_DOMAIN;
            const AUTH0_CLIENT_ID = import.meta.env.VITE_AUTH0_CLIENT_ID;
            const AUTH0_AUDIENCE = import.meta.env.VITE_AUTH0_AUDIENCE;
            const redirectUri = window.location.origin;
            
            const auth0LoginUrl = `https://${AUTH0_DOMAIN}/authorize?` +
              `client_id=${encodeURIComponent(AUTH0_CLIENT_ID)}` +
              `&audience=${encodeURIComponent(AUTH0_AUDIENCE)}` +
              `&response_type=code` +
              `&scope=openid%20profile%20email` +
              `&redirect_uri=${encodeURIComponent(redirectUri)}`;
              
            window.location.href = auth0LoginUrl;
          }}
        >
          Go to Login
        </Button>
      </Box>
    );
  }
  
  // Render success state
  if (state === InvitationState.SUCCESS) {
    return (
      <Box
        sx={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          p: 3
        }}
      >
        <Alert
          severity="success"
          sx={{
            width: '100%',
            mb: 3,
            '& .MuiAlert-message': {
              width: '100%'
            }
          }}
        >
          <Typography variant="h6" component="div" sx={{ mb: 1 }}>
            Password Setup Complete
          </Typography>
          <Typography variant="body2">
            Your password has been set successfully. You will be redirected to the Auth0 login page shortly.
          </Typography>
        </Alert>
        
        <CircularProgress size={24} sx={{ mb: 2 }} />
        <Typography variant="body2" color="text.secondary">
          Redirecting to Auth0 login page...
        </Typography>
      </Box>
    );
  }
  
  // Render form state
  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        width: '100%',
        maxWidth: '500px',
        mx: 'auto',
        p: 3
      }}
    >
      <Typography variant="h5" component="h1" gutterBottom sx={{ mb: 3 }}>
        Set Up Your Password
      </Typography>
      
      <UserEmailDisplay value={userEmail} />
      <OrganizationNameDisplay value={orgName} />
      
      <Paper elevation={1} sx={{ p: 3, mb: 3 }}>
        <form onSubmit={handleSubmit}>
          {/* Password field */}
          <TextField
            fullWidth
            label="Password"
            type={showPassword ? 'text' : 'password'}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={!!passwordError}
            helperText={passwordError}
            margin="normal"
            required
            InputProps={{
              endAdornment: (
                <InputAdornment position="end">
                  <IconButton
                    aria-label="toggle password visibility"
                    onClick={handleTogglePasswordVisibility}
                    edge="end"
                  >
                    {showPassword ? <VisibilityOff /> : <Visibility />}
                  </IconButton>
                </InputAdornment>
              ),
            }}
          />
          
          {/* Password strength indicator */}
          <PasswordStrengthIndicator validationResult={validationResult} />
          
          {/* Confirm password field */}
          <TextField
            fullWidth
            label="Confirm Password"
            type={showConfirmPassword ? 'text' : 'password'}
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            error={!!confirmPasswordError}
            helperText={confirmPasswordError}
            margin="normal"
            required
            InputProps={{
              endAdornment: (
                <InputAdornment position="end">
                  <IconButton
                    aria-label="toggle confirm password visibility"
                    onClick={handleToggleConfirmPasswordVisibility}
                    edge="end"
                  >
                    {showConfirmPassword ? <VisibilityOff /> : <Visibility />}
                  </IconButton>
                </InputAdornment>
              ),
            }}
          />
          
          {/* Submit button */}
          <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end' }}>
            <Button
              type="submit"
              variant="contained"
              color="primary"
              disabled={!isFormValid() || state === InvitationState.SUBMITTING}
              sx={{ minWidth: '150px' }}
            >
              {state === InvitationState.SUBMITTING ? (
                <CircularProgress size={24} color="inherit" />
              ) : (
                'Set Password'
              )}
            </Button>
          </Box>
        </form>
      </Paper>
      
      <Typography variant="body2" color="text.secondary" align="center">
        After setting your password, you'll be redirected to the Auth0 login page.
      </Typography>
    </Box>
  );
};

export default InvitationHandler;
