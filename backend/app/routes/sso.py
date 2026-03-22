"""
SSO (Single Sign-On) — Okta / OIDC Integration
==================================================
Allows users to login via Okta instead of username/password.

HOW IT WORKS:
  1. User clicks "Login with Okta" on the frontend
  2. Browser redirects to Okta login page
  3. User enters Okta credentials (or uses MFA)
  4. Okta verifies identity and redirects back to LBBS
  5. LBBS receives user info from Okta
  6. LBBS creates/updates local user and issues JWT token
  7. User is logged in — same experience as regular login

WHY SSO FOR 1000 SCHOOLS:
  Without SSO: 2,500 users each have a separate LBBS password
    → Users forget passwords
    → Admins reset passwords all day
    → No MFA enforcement
    → No central access control

  With SSO: 2,500 users login with their existing district credentials
    → One password for everything (Active Directory)
    → MFA enforced by Okta
    → Disable in Okta = disabled everywhere
    → IT team manages one system, not dozens

SETUP REQUIREMENTS:
  1. Create Okta developer account (free): https://developer.okta.com
  2. Create an "Application" in Okta (Web, OIDC)
  3. Set redirect URI: http://localhost:8000/sso/callback
  4. Copy Client ID and Client Secret to .env
  5. Add Okta domain to .env

.env VARIABLES NEEDED:
  OKTA_ENABLED=true
  OKTA_DOMAIN=dev-123456.okta.com
  OKTA_CLIENT_ID=0oa1bcde2fghij3klm4n
  OKTA_CLIENT_SECRET=your-client-secret
  OKTA_REDIRECT_URI=http://localhost:8000/sso/callback
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from authlib.integrations.starlette_client import OAuth, OAuthError
from app.core.database import get_db
from app.core.config import settings
from app.core.security import hash_password, create_access_token
from app.models.user import User
import uuid

router = APIRouter(prefix="/sso", tags=["SSO Authentication"])

# ── Initialize OAuth client ──
oauth = OAuth()

# Only register Okta if configured
# This allows the app to work WITHOUT Okta (local development)
OKTA_ENABLED = getattr(settings, "OKTA_ENABLED", "false").lower() == "true"

if OKTA_ENABLED:
    OKTA_DOMAIN = getattr(settings, "OKTA_DOMAIN", "")
    oauth.register(
        name="okta",
        client_id=getattr(settings, "OKTA_CLIENT_ID", ""),
        client_secret=getattr(settings, "OKTA_CLIENT_SECRET", ""),
        server_metadata_url=f"https://{OKTA_DOMAIN}/.well-known/openid-configuration",
        client_kwargs={
            "scope": "openid profile email groups",
            # "groups" scope gives us Okta group memberships
            # which we map to LBBS roles
        },
    )


# ── Group to Role Mapping ──
# Same as SCIM — consistent role mapping across SSO and provisioning
GROUP_TO_ROLE = {
    "LBBS-Admins": "lbb_admin",
    "LBBS-IT-Support": "it_support",
    "LBBS-School-Admins": "school_admin",
    "LBBS-Volunteers": "volunteer",
    "Everyone": "volunteer",  # Default Okta group
}


def map_okta_groups_to_role(groups: list) -> str:
    """Map Okta group memberships to LBBS role."""
    role_priority = ["lbb_admin", "it_support", "school_admin", "volunteer"]
    for priority_role in role_priority:
        for group in groups:
            if GROUP_TO_ROLE.get(group) == priority_role:
                return priority_role
    return "volunteer"


# =============================================================
# GET /sso/status — Check if SSO is enabled
# =============================================================
@router.get("/status")
async def sso_status():
    """
    Returns whether SSO is configured and enabled.
    Frontend uses this to decide whether to show "Login with Okta" button.
    """
    return {
        "sso_enabled": OKTA_ENABLED,
        "provider": "Okta" if OKTA_ENABLED else None,
        "message": "SSO is enabled" if OKTA_ENABLED else "SSO is not configured. Set OKTA_ENABLED=true in .env",
    }


# =============================================================
# GET /sso/login — Redirect to Okta Login Page
# =============================================================
@router.get("/login")
async def sso_login(request: Request):
    """
    Redirects the user to Okta's login page.

    Flow:
      1. User clicks "Login with Okta" on frontend
      2. Frontend calls GET /sso/login
      3. This endpoint redirects to Okta
      4. User sees Okta login form
      5. User enters credentials + MFA
      6. Okta redirects back to /sso/callback

    The redirect_uri tells Okta where to send the user after login.
    """
    if not OKTA_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="SSO is not configured. Set OKTA_ENABLED=true and configure Okta credentials in .env"
        )

    redirect_uri = getattr(settings, "OKTA_REDIRECT_URI", "http://localhost:8000/sso/callback")

    return await oauth.okta.authorize_redirect(request, redirect_uri)


# =============================================================
# GET /sso/callback — Handle Okta Response
# =============================================================
@router.get("/callback")
async def sso_callback(
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Handles the redirect from Okta after successful login.

    Flow:
      1. Okta redirects here with an authorization code
      2. We exchange the code for tokens (server-to-server)
      3. We get the user's info from Okta (email, name, groups)
      4. We find or create the user in our database
      5. We issue our own JWT token
      6. We redirect to the frontend dashboard

    IMPORTANT:
      The authorization code exchange happens server-to-server.
      The user's Okta credentials NEVER touch our application.
      We only receive the user's profile info AFTER Okta verifies them.
    """
    if not OKTA_ENABLED:
        raise HTTPException(status_code=503, detail="SSO is not configured")

    try:
        # Exchange authorization code for tokens
        token = await oauth.okta.authorize_access_token(request)
    except OAuthError as e:
        raise HTTPException(
            status_code=401,
            detail=f"SSO authentication failed: {str(e)}"
        )

    # Extract user info from Okta's ID token
    user_info = token.get("userinfo", {})
    email = user_info.get("email", "")
    first_name = user_info.get("given_name", "")
    last_name = user_info.get("family_name", "")
    okta_groups = user_info.get("groups", [])
    preferred_username = user_info.get("preferred_username", email.split("@")[0])

    if not email:
        raise HTTPException(status_code=400, detail="Email not provided by Okta")

    # ── Find or Create User ──
    # Check if user already exists (by email)
    user = db.query(User).filter(User.email == email).first()

    if user:
        # User exists — update their info from Okta (in case it changed)
        user.first_name = first_name or user.first_name
        user.last_name = last_name or user.last_name
        if okta_groups:
            user.role = map_okta_groups_to_role(okta_groups)
        user.is_active = True  # SSO users are always active (Okta controls access)
        db.commit()
        db.refresh(user)
    else:
        # New user — create account automatically (Just-In-Time provisioning)
        user = User(
            id=str(uuid.uuid4()),
            username=preferred_username,
            email=email,
            password_hash=hash_password(str(uuid.uuid4())),  # Random — SSO users don't use passwords
            first_name=first_name,
            last_name=last_name,
            phone_number="",
            role=map_okta_groups_to_role(okta_groups),
            is_active=True,  # SSO users are active immediately
            affiliation="",
            security_question_1="SSO Login via Okta",
            security_answer_1=hash_password("sso-okta"),
            security_question_2="SSO Login via Okta",
            security_answer_2=hash_password("sso-okta"),
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    # ── Issue LBBS JWT Token ──
    # Now the user has a local account. Create our own JWT token
    # so the rest of the app works exactly the same.
    access_token = create_access_token({"sub": str(user.id), "role": user.role})

    # ── Redirect to Frontend ──
    # Send the token to the frontend via URL parameter
    # The frontend will store it in localStorage
    frontend_url = getattr(settings, "FRONTEND_URL", "http://localhost:5173")
    redirect_url = f"{frontend_url}/sso/callback?token={access_token}&user={user.username}&role={user.role}&first_name={user.first_name}"

    return RedirectResponse(url=redirect_url)


# =============================================================
# GET /sso/logout — Logout from Okta
# =============================================================
@router.get("/logout")
async def sso_logout():
    """
    Redirects to Okta's logout endpoint.
    This logs the user out of BOTH LBBS and Okta.

    Without this:
      User clicks "Logout" in LBBS
      → LBBS token is cleared
      → But Okta session is still active
      → Clicking "Login with Okta" again auto-logs them back in
      → User thinks they can't logout!

    With this:
      User clicks "Logout"
      → LBBS token is cleared
      → Okta session is terminated
      → Next login requires full Okta authentication
    """
    if not OKTA_ENABLED:
        return {"message": "SSO not configured"}

    OKTA_DOMAIN = getattr(settings, "OKTA_DOMAIN", "")
    frontend_url = getattr(settings, "FRONTEND_URL", "http://localhost:5173")

    logout_url = (
        f"https://{OKTA_DOMAIN}/oauth2/default/v1/logout"
        f"?post_logout_redirect_uri={frontend_url}/login"
        f"&client_id={getattr(settings, 'OKTA_CLIENT_ID', '')}"
    )

    return RedirectResponse(url=logout_url)


# =============================================================
# GET /sso/userinfo — Get Current SSO User Info
# =============================================================
@router.get("/userinfo")
async def sso_userinfo(
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Returns current user info.
    Useful for the frontend to check SSO session status.
    """
    return {
        "sso_enabled": OKTA_ENABLED,
        "provider": "Okta",
        "message": "Use /sso/login to authenticate via Okta",
    }
