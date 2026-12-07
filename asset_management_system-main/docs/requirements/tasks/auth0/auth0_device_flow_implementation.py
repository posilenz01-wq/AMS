"""
Auth0 Device Authorization Flow Implementation

This module provides a complete implementation of the Auth0 Device Authorization Flow
for the RFID Edge Application installer. It handles the entire authentication process,
including device code request, token polling, JWT verification, and secure token storage.

Usage:
    auth_client = DeviceFlowAuthClient(config)
    auth_client.authenticate()
    headers = auth_client.get_headers()
"""

import os
import json
import time
import base64
import hashlib
import logging
import webbrowser
import threading
import requests
import qrcode
from typing import Dict, Any, Optional, Tuple
from pathlib import Path
from datetime import datetime, timedelta
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
from jose import jwt, jwk
from jose.utils import base64url_decode

# Configure logging
logger = logging.getLogger(__name__)


class DeviceFlowAuthClient:
    """
    Auth0 Device Authorization Flow client for the RFID Edge Application installer.
    
    This class handles the complete Device Flow authentication process, including:
    - Requesting a device code from Auth0
    - Displaying the verification URI and user code to the user
    - Polling for the access token until login completes
    - Verifying and decoding the JWT token
    - Securely storing and reusing tokens
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the Auth0 Device Flow client with configuration.
        
        Args:
            config: Authentication configuration dictionary containing:
                - domain: Auth0 domain (e.g., "mytenant.us.auth0.com")
                - client_id: Auth0 client ID
                - audience: API identifier
                - scope: Space-separated list of scopes (e.g., "openid profile email offline_access")
                - organization: (Optional) Organization ID or name
                - config_dir: (Optional) Directory to store tokens
        """
        # Auth0 configuration
        self.domain = config.get("domain", "")
        self.client_id = config.get("client_id", "")
        self.audience = config.get("audience", "")
        self.scope = config.get("scope", "openid profile email offline_access")
        self.organization = config.get("organization", None)
        
        # Token management
        self.token_expiry_buffer = config.get("token_expiry_buffer", 300)  # 5 minutes
        self.tokens = None
        self.jwks = None
        
        # Configure token storage
        config_dir = config.get("config_dir", "")
        if not config_dir:
            config_dir = os.path.join(os.path.expanduser("~"), ".rfid-edge-app")
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(exist_ok=True, parents=True)
        
        # Device ID for encryption
        self.device_id_file = self.config_dir / "device-id"
        self.device_id = self._get_or_create_device_id()
        
        # Token file
        self.token_file = self.config_dir / "auth_tokens.enc"
        
        # Load cached tokens if available
        self._load_cached_tokens()
        
        logger.info(f"Initialized Auth0 Device Flow client for domain: {self.domain}")
    
    def authenticate(self, auto_open_browser: bool = True, show_qr: bool = True) -> bool:
        """
        Perform the Device Authorization Flow authentication.
        
        Args:
            auto_open_browser: Whether to automatically open the browser
            show_qr: Whether to display a QR code for the verification URI
            
        Returns:
            bool: True if authentication was successful, False otherwise
        """
        # Check if we already have valid tokens
        if self.is_token_valid():
            logger.info("Using existing valid tokens")
            return True
        
        # Request device code
        device_code_resp = self.request_device_code()
        if not device_code_resp:
            logger.error("Failed to get device code")
            return False
        
        # Extract device code information
        device_code = device_code_resp.get("device_code")
        user_code = device_code_resp.get("user_code")
        verification_uri = device_code_resp.get("verification_uri")
        verification_uri_complete = device_code_resp.get("verification_uri_complete")
        expires_in = device_code_resp.get("expires_in", 900)  # Default 15 minutes
        interval = device_code_resp.get("interval", 5)  # Default 5 seconds
        
        # Display authentication instructions
        self._display_auth_instructions(
            user_code, 
            verification_uri, 
            verification_uri_complete, 
            show_qr
        )
        
        # Open browser if requested
        if auto_open_browser and verification_uri_complete:
            webbrowser.open(verification_uri_complete)
        
        # Start polling for token in a separate thread
        polling_thread = threading.Thread(
            target=self._poll_for_token_with_ui,
            args=(device_code, interval, expires_in)
        )
        polling_thread.daemon = True
        polling_thread.start()
        
        # Wait for polling to complete
        polling_thread.join()
        
        # Check if we got tokens
        if self.tokens and "access_token" in self.tokens:
            logger.info("Authentication successful")
            return True
        else:
            logger.error("Authentication failed")
            return False
    
    def request_device_code(self) -> Optional[Dict[str, Any]]:
        """
        Request a device code from Auth0.
        
        Returns:
            Dict containing device_code, user_code, verification_uri, etc. or None if failed
        """
        if not all([self.domain, self.client_id, self.audience]):
            logger.error("Missing required Auth0 configuration")
            return None
        
        try:
            url = f"https://{self.domain}/oauth/device/code"
            payload = {
                "client_id": self.client_id,
                "audience": self.audience,
                "scope": self.scope
            }
            
            # Add organization if provided
            if self.organization:
                payload["organization"] = self.organization
            
            logger.debug(f"Requesting device code from {url}")
            response = requests.post(url, json=payload)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to request device code: {e}")
            return None
    
    def _poll_for_token(self, device_code: str, interval: int, expires_in: int) -> bool:
        """
        Poll Auth0 for an access token using the device code.
        
        Args:
            device_code: The device code from the initial request
            interval: Polling interval in seconds
            expires_in: Expiration time in seconds
            
        Returns:
            bool: True if token was obtained, False otherwise
        """
        url = f"https://{self.domain}/oauth/token"
        payload = {
            "client_id": self.client_id,
            "device_code": device_code,
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code"
        }
        
        # Calculate expiration time
        start_time = time.time()
        end_time = start_time + expires_in
        current_interval = interval
        
        # Poll until we get a token or timeout
        while time.time() < end_time:
            try:
                logger.debug(f"Polling for token at {url}")
                response = requests.post(url, json=payload)
                data = response.json()
                
                # Check for success
                if response.status_code == 200 and "access_token" in data:
                    # Add expiry time to token data
                    expires_in = data.get("expires_in", 86400)  # Default to 24 hours
                    data["expires_at"] = time.time() + expires_in
                    
                    # Store tokens
                    self.tokens = data
                    self._store_tokens()
                    
                    return True
                
                # Handle error cases
                error = data.get("error", "")
                
                if error == "authorization_pending":
                    # User hasn't authorized yet, continue polling
                    logger.debug("Authorization pending, continuing to poll")
                elif error == "slow_down":
                    # Need to slow down polling
                    current_interval += 5
                    logger.debug(f"Slowing down polling to {current_interval} seconds")
                elif error in ["expired_token", "access_denied"]:
                    # Device code expired or user denied access
                    logger.error(f"Authentication failed: {error}")
                    return False
                else:
                    # Unexpected error
                    logger.error(f"Error polling for token: {error}")
                    return False
                
            except Exception as e:
                logger.error(f"Exception while polling for token: {e}")
            
            # Wait before polling again
            time.sleep(current_interval)
        
        # If we get here, we timed out
        logger.error("Device code expired")
        return False
    
    def _poll_for_token_with_ui(self, device_code: str, interval: int, expires_in: int) -> bool:
        """
        Poll for token with UI updates.
        
        Args:
            device_code: The device code from the initial request
            interval: Polling interval in seconds
            expires_in: Expiration time in seconds
            
        Returns:
            bool: True if token was obtained, False otherwise
        """
        # Calculate expiration time
        start_time = time.time()
        end_time = start_time + expires_in
        
        # Print initial status
        print("\nWaiting for authentication...")
        print(f"Code expires in {expires_in} seconds\n")
        
        result = self._poll_for_token(device_code, interval, expires_in)
        
        if result:
            print("\n✓ Authentication successful!")
            
            # Verify and decode the token
            if "id_token" in self.tokens:
                try:
                    decoded = self.verify_and_decode_jwt(self.tokens["id_token"])
                    if decoded:
                        print(f"\nAuthenticated as: {decoded.get('name', 'Unknown')}")
                        print(f"Email: {decoded.get('email', 'Unknown')}")
                        
                        # Display organization info if available
                        org = decoded.get("org_id") or decoded.get("org_name")
                        if org:
                            print(f"Organization: {org}")
                except Exception as e:
                    logger.error(f"Error decoding token: {e}")
        else:
            print("\n✗ Authentication failed or timed out")
            
        return result
    
    def _display_auth_instructions(
        self, 
        user_code: str, 
        verification_uri: str, 
        verification_uri_complete: str = None,
        show_qr: bool = True
    ) -> None:
        """
        Display authentication instructions to the user.
        
        Args:
            user_code: The user code to be entered
            verification_uri: The verification URI
            verification_uri_complete: The verification URI with the code included
            show_qr: Whether to display a QR code
        """
        print("\n" + "=" * 60)
        print("                 DEVICE AUTHENTICATION")
        print("=" * 60)
        print("\nTo authenticate, please follow these steps:")
        print(f"\n1. Visit: {verification_uri}")
        print(f"\n2. Enter code: {user_code}")
        
        if verification_uri_complete:
            print(f"\nOr use this direct link: {verification_uri_complete}")
        
        # Generate and display QR code if requested
        if show_qr and verification_uri_complete:
            try:
                self._display_qr_code(verification_uri_complete)
            except Exception as e:
                logger.error(f"Failed to display QR code: {e}")
        
        print("\n" + "=" * 60)
    
    def _display_qr_code(self, url: str) -> None:
        """
        Generate and display a QR code for the verification URI.
        
        Args:
            url: The URL to encode in the QR code
        """
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(url)
            qr.make(fit=True)
            
            # Create ASCII QR code
            qr_ascii = qr.get_matrix()
            
            print("\nScan this QR code to authenticate:")
            print()
            
            # Print ASCII QR code
            for row in qr_ascii:
                print("  " + "".join("██" if cell else "  " for cell in row))
            
            print()
        except Exception as e:
            logger.error(f"Failed to generate QR code: {e}")
    
    def verify_and_decode_jwt(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Verify and decode a JWT token.
        
        Args:
            token: The JWT token to verify and decode
            
        Returns:
            Dict containing the decoded token claims or None if verification fails
        """
        try:
            # Get the key ID from the token header
            header = jwt.get_unverified_header(token)
            kid = header.get("kid")
            
            if not kid:
                logger.error("No 'kid' found in token header")
                return None
            
            # Get the JWKS if we don't have it already
            if not self.jwks:
                self._get_jwks()
            
            if not self.jwks:
                logger.error("Failed to get JWKS")
                return None
            
            # Find the key with matching kid
            rsa_key = None
            for key in self.jwks.get("keys", []):
                if key.get("kid") == kid:
                    rsa_key = key
                    break
            
            if not rsa_key:
                logger.error(f"No matching key found for kid: {kid}")
                return None
            
            # Verify the token
            payload = jwt.decode(
                token,
                rsa_key,
                algorithms=["RS256"],
                audience=self.client_id,
                issuer=f"https://{self.domain}/"
            )
            
            return payload
            
        except jwt.ExpiredSignatureError:
            logger.error("Token has expired")
        except jwt.JWTClaimsError as e:
            logger.error(f"Invalid claims: {e}")
        except jwt.JWTError as e:
            logger.error(f"Invalid token: {e}")
        except Exception as e:
            logger.error(f"Error verifying token: {e}")
        
        return None
    
    def _get_jwks(self) -> None:
        """
        Get the JSON Web Key Set (JWKS) from Auth0.
        """
        try:
            jwks_url = f"https://{self.domain}/.well-known/jwks.json"
            response = requests.get(jwks_url)
            response.raise_for_status()
            self.jwks = response.json()
        except Exception as e:
            logger.error(f"Failed to get JWKS: {e}")
            self.jwks = None
    
    def refresh_token(self) -> bool:
        """
        Refresh the access token using the refresh token.
        
        Returns:
            bool: True if token refresh was successful, False otherwise
        """
        if not self.tokens or "refresh_token" not in self.tokens:
            logger.error("No refresh token available")
            return False
        
        try:
            url = f"https://{self.domain}/oauth/token"
            payload = {
                "grant_type": "refresh_token",
                "client_id": self.client_id,
                "refresh_token": self.tokens["refresh_token"]
            }
            
            logger.debug(f"Refreshing token from {url}")
            response = requests.post(url, json=payload)
            response.raise_for_status()
            
            # Parse response
            token_data = response.json()
            
            # Add expiry time to token data
            expires_in = token_data.get("expires_in", 86400)  # Default to 24 hours
            token_data["expires_at"] = time.time() + expires_in
            
            # Preserve the refresh token if not returned
            if "refresh_token" not in token_data and "refresh_token" in self.tokens:
                token_data["refresh_token"] = self.tokens["refresh_token"]
            
            self.tokens = token_data
            self._store_tokens()
            
            logger.info("Successfully refreshed token")
            return True
            
        except Exception as e:
            logger.error(f"Failed to refresh token: {e}")
            return False
    
    def is_token_valid(self) -> bool:
        """
        Check if the current token is valid and not expired.
        
        Returns:
            bool: True if the token is valid, False otherwise
        """
        if not self.tokens or "access_token" not in self.tokens:
            return False
        
        # Check if token is expired or about to expire
        expiry_time = self.tokens.get("expires_at", 0)
        current_time = time.time()
        
        # If token is about to expire but we have a refresh token, try to refresh
        if expiry_time <= (current_time + self.token_expiry_buffer):
            if "refresh_token" in self.tokens:
                return self.refresh_token()
            return False
        
        return True
    
    def get_token(self) -> Optional[str]:
        """
        Get a valid access token, refreshing if necessary.
        
        Returns:
            str: The access token or None if not available
        """
        if not self.is_token_valid():
            if "refresh_token" in self.tokens:
                if not self.refresh_token():
                    return None
            else:
                return None
        
        return self.tokens.get("access_token")
    
    def get_headers(self) -> Dict[str, str]:
        """
        Get authorization headers for API requests.
        
        Returns:
            Dict containing the Authorization header with bearer token
        """
        token = self.get_token()
        if token:
            return {"Authorization": f"Bearer {token}"}
        return {}
    
    def _get_or_create_device_id(self) -> str:
        """
        Get the device ID or create a new one if it doesn't exist.
        
        Returns:
            str: The device ID
        """
        if self.device_id_file.exists():
            return self.device_id_file.read_text().strip()
        
        # Generate a new device ID
        device_id = self._generate_device_id()
        self.device_id_file.write_text(device_id)
        return device_id
    
    def _generate_device_id(self) -> str:
        """
        Generate a unique device ID.
        
        Returns:
            str: A unique device ID
        """
        # Collect system information
        import platform
        import uuid
        
        system_info = {
            "hostname": platform.node(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python_version": platform.python_version(),
            "mac_address": uuid.getnode(),
            "timestamp": datetime.now().isoformat()
        }
        
        # Create a hash of the system information
        data = json.dumps(system_info, sort_keys=True).encode()
        return hashlib.sha256(data).hexdigest()
    
    def _generate_encryption_key(self, device_id: str) -> bytes:
        """
        Generate an encryption key from the device ID.
        
        Args:
            device_id: The device ID
            
        Returns:
            bytes: The encryption key
        """
        # Use PBKDF2 to derive a key from the device ID
        salt = b"rfid-edge-app-device-flow-salt"
        iterations = 100000
        key_length = 32  # 256 bits
        
        dk = hashlib.pbkdf2_hmac("sha256", device_id.encode(), salt, iterations, key_length)
        return dk
    
    def _encrypt_data(self, data: Dict[str, Any]) -> str:
        """
        Encrypt data using the device ID as the encryption key.
        
        Args:
            data: The data to encrypt
            
        Returns:
            str: The encrypted data as a base64 string
        """
        # Generate encryption key
        key = self._generate_encryption_key(self.device_id)
        
        # Convert data to JSON
        json_data = json.dumps(data).encode()
        
        # Pad the data
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(json_data) + padder.finalize()
        
        # Generate a random IV
        iv = os.urandom(16)
        
        # Create cipher
        cipher = Cipher(
            algorithms.AES(key),
            modes.CBC(iv),
            backend=default_backend()
        )
        
        # Encrypt the data
        encryptor = cipher.encryptor()
        encrypted_data = encryptor.update(padded_data) + encryptor.finalize()
        
        # Combine IV and encrypted data and encode as base64
        result = base64.b64encode(iv + encrypted_data).decode("utf-8")
        return result
    
    def _decrypt_data(self, encrypted_data: str) -> Dict[str, Any]:
        """
        Decrypt data using the device ID as the encryption key.
        
        Args:
            encrypted_data: The encrypted data as a base64 string
            
        Returns:
            Dict: The decrypted data
        """
        # Generate encryption key
        key = self._generate_encryption_key(self.device_id)
        
        # Decode base64
        data = base64.b64decode(encrypted_data)
        
        # Extract IV (first 16 bytes)
        iv = data[:16]
        encrypted_data = data[16:]
        
        # Create cipher
        cipher = Cipher(
            algorithms.AES(key),
            modes.CBC(iv),
            backend=default_backend()
        )
        
        # Decrypt the data
        decryptor = cipher.decryptor()
        padded_data = decryptor.update(encrypted_data) + decryptor.finalize()
        
        # Unpad the data
        unpadder = padding.PKCS7(128).unpadder()
        json_data = unpadder.update(padded_data) + unpadder.finalize()
        
        # Parse JSON
        return json.loads(json_data.decode())
    
    def _store_tokens(self) -> None:
        """
        Store tokens securely.
        """
        if not self.tokens:
            return
        
        try:
            encrypted = self._encrypt_data(self.tokens)
            self.token_file.write_text(encrypted)
            logger.debug("Tokens stored securely")
        except Exception as e:
            logger.error(f"Failed to store tokens: {e}")
    
    def _load_cached_tokens(self) -> None:
        """
        Load cached tokens if available.
        """
        if not self.token_file.exists():
            self.tokens = None
            return
        
        try:
            encrypted = self.token_file.read_text()
            self.tokens = self._decrypt_data(encrypted)
            logger.debug("Loaded cached tokens")
        except Exception as e:
            logger.error(f"Failed to load cached tokens: {e}")
            self.tokens = None


def main():
    """
    Example usage of the DeviceFlowAuthClient.
    """
    import argparse
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Auth0 Device Flow Authentication")
    parser.add_argument("--domain", required=True, help="Auth0 domain (e.g., mytenant.us.auth0.com)")
    parser.add_argument("--client-id", required=True, help="Auth0 client ID")
    parser.add_argument("--audience", required=True, help="API identifier")
    parser.add_argument("--scope", default="openid profile email offline_access", help="Space-separated list of scopes")
    parser.add_argument("--organization", help="Organization ID or name")
    parser.add_argument("--no-browser", action="store_true", help="Don't open browser automatically")
    parser.add_argument("--no-qr", action="store_true", help="Don't display QR code")
    parser.add_argument("--config-dir", help="Directory to store tokens")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Create configuration
    config = {
        "domain": args.domain,
        "client_id": args.client_id,
        "audience": args.audience,
        "scope": args.scope,
        "organization": args.organization,
        "config_dir": args.config_dir
    }
    
    # Create client and authenticate
    auth_client = DeviceFlowAuthClient(config)
    success = auth_client.authenticate(
        auto_open_browser=not args.no_browser,
        show_qr=not args.no_qr
    )
    
    if success:
        # Get token information
        token = auth_client.get_token()
        if token:
            print("\nToken information:")
            
            # Decode token without verification to show information
            try:
                decoded = jwt.get_unverified_claims(token)
                print(f"Subject: {decoded.get('sub', 'Unknown')}")
                print(f"Expires: {datetime.fromtimestamp(decoded.get('exp', 0))}")
                
                # Show scopes
                scopes = decoded.get("scope", "").split()
                if scopes:
                    print("\nGranted scopes:")
                    for scope in scopes:
                        print(f"- {scope}")
            except Exception as e:
                print(f"Error decoding token: {e}")
    
    return 0


if __name__ == "__main__":
    main()