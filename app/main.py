



# =========================================================
# 1. IMPORTS AND PAGE CONFIGURATION
# =========================================================

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.express as px
import fitz
import re
import io
import random
import json
import time
import ollama
from supabase import create_client
from datetime import datetime
from xml.sax.saxutils import escape
from modules.career_digital_twin import build_career_twin
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from modules.recommendation_engine import (
    rank_internships,
    calculate_match
)

from modules.ml_model import predict_suitability
from modules.internship_sources import (
    DOMAIN_OPTIONS,
    GREENHOUSE_BOARDS,
    LEVER_SITES,
    MAX_LISTING_AGE_DAYS,
    combine_internship_sources,
    fetch_greenhouse_internships,
    fetch_lever_internships,
    filter_recent_internships,
    filter_internships_by_core_fields,
    fetch_adzuna_internships,
    fetch_jobicy_internships,
    hide_unavailable_columns,
)
# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="InternAlign AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)
# =========================================================
# SUPABASE CONNECTION
# =========================================================

if "supabase_client" not in st.session_state:

    st.session_state.supabase_client = create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )

EMAIL_REDIRECT_URL = st.secrets.get(
    "APP_URL",
    "http://localhost:8501"
)


# =========================================================
# PASSWORD RECOVERY HANDLER
# =========================================================

if "password_recovery_active" not in st.session_state:
    st.session_state.password_recovery_active = False

if "password_recovery_error" not in st.session_state:
    st.session_state.password_recovery_error = None


# Read recovery details from the URL

recovery_token_hash = st.query_params.get("token_hash")
recovery_type = st.query_params.get("type")


# Verify the recovery link

if recovery_token_hash and recovery_type == "recovery":

    try:

        st.session_state.supabase_client.auth.verify_otp(
            {
                "token_hash": recovery_token_hash,
                "type": "recovery"
            }
        )

        st.session_state.password_recovery_active = True
        st.session_state.password_recovery_error = None

        # Remove the recovery token from the browser URL
        st.query_params.clear()

    except Exception as e:

        st.session_state.password_recovery_active = False
        st.session_state.password_recovery_error = str(e)

        st.query_params.clear()


# =========================================================
# SET NEW PASSWORD PAGE
# =========================================================

if st.session_state.password_recovery_active:

    st.title("🔐 InternAlign AI")
    st.subheader("Set Your New Password")

    st.write(
        "Your recovery link has been verified. "
        "Please choose a new password."
    )

    with st.form("new_password_form"):

        new_password = st.text_input(
            "New Password",
            type="password"
        )

        confirm_new_password = st.text_input(
            "Confirm New Password",
            type="password"
        )

        update_password_button = st.form_submit_button(
            "Update Password",
            use_container_width=True
        )

    if update_password_button:

        if not new_password or not confirm_new_password:

            st.warning("Please fill in both password fields.")

        elif new_password != confirm_new_password:

            st.error("Passwords do not match.")

        elif len(new_password) < 6:

            st.error("Password must contain at least 6 characters.")

        else:

            try:

                st.session_state.supabase_client.auth.update_user(
                    {
                        "password": new_password
                    }
                )

                # End the recovery session
                try:
                    st.session_state.supabase_client.auth.sign_out()
                except Exception:
                    pass

                st.session_state.password_recovery_active = False
                st.session_state.authenticated = False
                st.session_state.profile_loaded = False
                st.session_state.user_id = None
                st.session_state.user_email = None

                st.success(
                    "Password updated successfully! "
                    "Please log in using your new password."
                )

                st.rerun()

            except Exception as e:

                st.error(f"Unable to update password: {e}")

    st.stop()


# Display recovery errors

if st.session_state.password_recovery_error:

    st.error(
        "Password recovery failed. "
        "The link may have expired or already been used. "
        "Please request a new reset link."
    )

    st.session_state.password_recovery_error = None


signup_token_hash = st.query_params.get("token_hash")
signup_confirmation_type = st.query_params.get("type")

if signup_confirmation_type == "signup":
    if signup_token_hash:
        try:
            response = st.session_state.supabase_client.auth.verify_otp(
                {
                    "token_hash": signup_token_hash,
                    "type": "signup",
                }
            )

            if response.user is None:
                raise ValueError(
                    "The email confirmation did not return a user."
                )

            if response.session is not None:
                st.session_state.authenticated = True
                st.session_state.user_id = response.user.id
                st.session_state.user_email = response.user.email
                st.success("Email verified. You are now signed in.")
            else:
                st.session_state.email_confirmation_notice = (
                    "Email verified. Please log in to continue."
                )

        except Exception as error:
            st.session_state.email_confirmation_error = str(error)
        finally:
            st.query_params.clear()
    else:
        st.session_state.email_confirmation_notice = (
            "Email confirmed. Please log in to continue."
        )
        st.query_params.clear()


# =========================================================
# USER LOGIN AND REGISTRATION
# =========================================================

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "pending_confirmation_email" not in st.session_state:
    st.session_state.pending_confirmation_email = None

if "pending_confirmation_expires_at" not in st.session_state:
    st.session_state.pending_confirmation_expires_at = None

SIGNUP_OTP_TTL_SECONDS = 120


if not st.session_state.authenticated:

    st.title("🎯 InternAlign AI")
    st.subheader("Welcome! Please Login or Register")

    login_tab, register_tab = st.tabs(
        ["Login", "Register"]
    )


    # =====================================================
    # LOGIN
    # =====================================================

    with login_tab:

        confirmation_notice = st.session_state.pop(
            "email_confirmation_notice",
            None
        )
        if confirmation_notice:
            st.success(confirmation_notice)

        confirmation_error = st.session_state.pop(
            "email_confirmation_error",
            None
        )
        if confirmation_error:
            st.error(
                "Email verification failed. The link may have expired or "
                f"already been used. Details: {confirmation_error}"
            )

        with st.form("login_form"):

            login_email = st.text_input("Email")

            login_password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login_button:

            try:

                if not login_email or not login_password:

                    st.warning("Please enter email and password.")

                else:

                    response = (
                        st.session_state.supabase_client
                        .auth.sign_in_with_password(
                            {
                                "email": login_email.strip(),
                                "password": login_password
                            }
                        )
                    )

                    user = response.user
                    if user is None:
                        st.error("Login failed: Supabase returned no user.")
                    elif not (
                        user.email_confirmed_at or user.confirmed_at
                    ):
                        if response.session is not None:
                            st.session_state.supabase_client.auth.sign_out()
                        st.warning(
                            "Please verify your email using the link we sent "
                            "before logging in. You can resend it below."
                        )
                    else:
                        st.session_state.authenticated = True
                        st.session_state.user_id = user.id
                        st.session_state.user_email = user.email

                        st.success("Login successful!")

                        st.rerun()

            except Exception as e:

                error_message = str(e)
                normalized_error = error_message.casefold()
                if "email not confirmed" in normalized_error:
                    st.error(
                        "Please verify your email using the confirmation "
                        "link before logging in."
                    )
                elif "invalid login credentials" in normalized_error:
                    st.error(
                        "Email or password was rejected. If you recently "
                        "reset your password, clear any saved password and "
                        "type the new one manually. If it still fails, "
                        "request a fresh reset link and choose a new password."
                    )
                else:
                    st.error(f"Login failed: {error_message}")


        # =================================================
        # FORGOT PASSWORD
        # =================================================

        st.divider()

        st.subheader("Forgot Password?")

        with st.form("forgot_password_form"):

            recovery_email = st.text_input(
                "Enter your registered email",
                key="recovery_email"
            )

            reset_button = st.form_submit_button(
                "Send Password Reset Link",
                use_container_width=True
            )

        if reset_button:

            if not recovery_email:

                st.warning("Please enter your registered email.")

            else:

                try:

                    st.session_state.supabase_client.auth.reset_password_for_email(
                        recovery_email.strip(),
                        options={"redirect_to": EMAIL_REDIRECT_URL}
                    )

                    st.success(
                        "Password reset email requested. "
                        "Please check your inbox."
                    )

                except Exception as e:

                    st.error(
                        f"Password reset failed: {e}"
                    )


        # =================================================
        # RESEND CONFIRMATION EMAIL
        # =================================================

        st.divider()

        st.write("Didn't receive the confirmation email?")

        with st.form("resend_confirmation_form"):

            resend_email = st.text_input(
                "Email address",
                key="resend_confirmation_email"
            )

            resend_button = st.form_submit_button(
                "Resend Confirmation Email",
                use_container_width=True
            )

        if resend_button:

            if not resend_email.strip():

                st.warning("Please enter your email address first.")

            else:

                try:

                    confirmation_requested_at = time.time()
                    st.session_state.supabase_client.auth.resend(
                        {
                            "type": "signup",
                            "email": resend_email.strip(),
                            "options": {
                                "email_redirect_to": EMAIL_REDIRECT_URL
                            }
                        }
                    )

                    st.session_state.pending_confirmation_email = (
                        resend_email.strip()
                    )
                    st.session_state.pending_confirmation_expires_at = (
                        confirmation_requested_at + SIGNUP_OTP_TTL_SECONDS
                    )
                    st.info(
                        "Supabase accepted the confirmation request, but "
                        "delivery is not confirmed. Check Inbox, Spam, "
                        "Promotions, and All Mail. The code expires after "
                        "2 minutes; if it is still missing, check your SMTP "
                        "provider's delivery logs."
                    )

                except Exception as e:

                    st.error(
                        f"Unable to resend email: {e}"
                    )


    # =====================================================
    # REGISTRATION
    # =====================================================

    with register_tab:

        with st.form("register_form"):

            register_email = st.text_input(
                "Email Address"
            )

            register_password = st.text_input(
                "Create Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            register_button = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if register_button:

            if not register_email or not register_password:

                st.warning("Please fill in all required fields.")

            elif register_password != confirm_password:

                st.error("Passwords do not match.")

            elif len(register_password) < 6:

                st.error(
                    "Password must contain at least 6 characters."
                )

            else:

                try:

                    confirmation_requested_at = time.time()
                    response = (
                        st.session_state.supabase_client
                        .auth.sign_up(
                            {
                                "email": register_email.strip(),
                                "password": register_password,
                                "options": {
                                    "email_redirect_to": EMAIL_REDIRECT_URL
                                }
                            }
                        )
                    )

                    if response.user is not None:

                        if response.session is not None:
                            st.session_state.supabase_client.auth.sign_out()
                            st.error(
                                "The account was created, but Supabase email "
                                "confirmation is disabled. Enable Confirm "
                                "email in Supabase Authentication settings "
                                "before allowing new accounts to continue."
                            )

                        elif (
                            response.user.email_confirmed_at is not None
                            or response.user.confirmed_at is not None
                        ):
                            st.session_state.pending_confirmation_email = None
                            st.session_state.pending_confirmation_expires_at = (
                                None
                            )
                            st.info(
                                "This email already has a confirmed account. "
                                "Use the Login tab to sign in or reset your "
                                "password."
                            )

                        else:

                            st.info(
                                "Account created. Supabase accepted the "
                                "confirmation request, but delivery is not "
                                "confirmed. Check Inbox, Spam, Promotions, "
                                "and All Mail. Enter the 8-digit code from "
                                "the email below. It expires in 2 minutes; "
                                "request a new one if it expires. If no email "
                                "arrives, check your SMTP "
                                "provider's delivery logs or resend from "
                                "the Login tab."
                            )
                            st.session_state.pending_confirmation_email = (
                                register_email.strip()
                            )
                            st.session_state.pending_confirmation_expires_at = (
                                confirmation_requested_at
                                + SIGNUP_OTP_TTL_SECONDS
                            )

                    else:

                        st.error(
                            "Account creation failed. Please try again."
                        )

                except Exception as e:

                    st.error(f"Registration failed: {e}")

        pending_confirmation_email = (
            st.session_state.pending_confirmation_email
        )
        if pending_confirmation_email:
            st.write(
                f"Enter the confirmation code sent to "
                f"{pending_confirmation_email}."
            )

            expires_at = st.session_state.pending_confirmation_expires_at
            seconds_remaining = (
                max(0, int(expires_at - time.time() + 0.999))
                if expires_at is not None
                else 0
            )
            components.html(
                f"""
                <div id="otp-countdown" role="timer" aria-live="polite"></div>
                <script>
                    let remainingSeconds = {seconds_remaining};
                    const countdown = document.getElementById("otp-countdown");
                    function renderCountdown() {{
                        if (remainingSeconds <= 0) {{
                            countdown.textContent =
                                "Code expired. Request a new confirmation email.";
                            return;
                        }}
                        const minutes = Math.floor(remainingSeconds / 60);
                        const seconds = remainingSeconds % 60;
                        countdown.textContent = "Code expires in "
                            + String(minutes).padStart(2, "0") + ":"
                            + String(seconds).padStart(2, "0");
                        remainingSeconds -= 1;
                    }}
                    renderCountdown();
                    const countdownInterval = window.setInterval(() => {{
                        renderCountdown();
                        if (remainingSeconds <= 0) {{
                            window.clearInterval(countdownInterval);
                        }}
                    }}, 1000);
                </script>
                """,
                height=32,
            )

            with st.form("verify_signup_code_form"):
                confirmation_code = st.text_input(
                    "Confirmation code",
                    max_chars=8,
                )
                verify_code_button = st.form_submit_button(
                    "Verify Email",
                    use_container_width=True,
                )

            if verify_code_button:
                code = confirmation_code.strip()
                if expires_at is None or time.time() >= expires_at:
                    st.warning(
                        "This confirmation code has expired. Request a new "
                        "confirmation email from the Login tab."
                    )
                elif len(code) != 8 or not code.isdigit():
                    st.warning("Enter the 8-digit code from your email.")
                else:
                    try:
                        verification = (
                            st.session_state.supabase_client.auth.verify_otp(
                                {
                                    "email": pending_confirmation_email,
                                    "token": code,
                                    "type": "email",
                                }
                            )
                        )

                        if verification.user is None:
                            raise ValueError(
                                "Code verification did not return a user."
                            )

                        st.session_state.pending_confirmation_email = None
                        st.session_state.pending_confirmation_expires_at = (
                            None
                        )
                        if verification.session is not None:
                            st.session_state.authenticated = True
                            st.session_state.user_id = verification.user.id
                            st.session_state.user_email = (
                                verification.user.email
                            )
                            st.rerun()
                        else:
                            st.session_state.email_confirmation_notice = (
                                "Email verified. Please log in to continue."
                            )
                            st.rerun()

                    except Exception as error:
                        st.error(
                            f"Code verification failed: {error}"
                        )

    st.stop()

# =========================================================
# 2. PREMIUM DARK PURPLE THEME
# =========================================================

st.markdown("""
<style>

/* =====================================================
   MAIN BACKGROUND
===================================================== */

.stApp {
    background:
        radial-gradient(
            ellipse at 10% 0%,
            rgba(124,58,237,0.16),
            transparent 35%
        ),
        radial-gradient(
            ellipse at 90% 90%,
            rgba(79,70,229,0.12),
            transparent 35%
        ),
        linear-gradient(
            135deg,
            #0F0C1D,
            #17132C
        );

    color: #F8FAFC;
}

/* =====================================================
   MAIN CONTENT
===================================================== */

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1400px;
}

/* =====================================================
   HEADINGS
===================================================== */

h1, h2, h3, h4 {
    color: #E9D5FF !important;
    font-weight: 800 !important;
}

/* =====================================================
   GENERAL TEXT
===================================================== */

p, label, span {
    color: #E2E8F0;
}


/* =====================================================
   PREMIUM SIDEBAR DESIGN
===================================================== */

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #100D20 0%,
        #1B1532 55%,
        #251944 100%
    ) !important;

    border-right: 1px solid rgba(167, 139, 250, 0.30);
    box-shadow: 5px 0 25px rgba(0, 0, 0, 0.25);
}

/* SIDEBAR CONTENT */

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
}

/* SIDEBAR HEADINGS */

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #DDD6FE !important;
    font-weight: 800 !important;
}

/* NAVIGATION SPACING */

[data-testid="stSidebar"] [data-testid="stRadio"] {
    padding-top: 12px;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    color: #DDD6FE !important;
    font-size: 14px;
    font-weight: 600;
    padding: 9px 12px;
    border-radius: 11px;
    transition: all 0.25s ease;
}

/* NAVIGATION HOVER */

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: rgba(139, 92, 246, 0.18);
    color: #FFFFFF !important;
}

/* RADIO BUTTON ACCENT */

[data-testid="stSidebar"] [data-testid="stRadio"] input {
    accent-color: #A78BFA;
}

/* SIDEBAR DIVIDERS */

[data-testid="stSidebar"] hr {
    border-color: rgba(167, 139, 250, 0.22);
    margin: 18px 0;
}

/* SIDEBAR TEXT */

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span {
    color: #C4B5FD;
}

/* SIDEBAR FOOTER */

.sidebar-footer {
    background: rgba(124, 58, 237, 0.13);
    border: 1px solid rgba(167, 139, 250, 0.25);
    border-radius: 13px;
    padding: 13px;
    text-align: center;
    color: #DDD6FE;
    font-size: 12px;
    line-height: 1.7;
}
/* HIGHLIGHT SELECTED SIDEBAR MENU */

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: linear-gradient(
        90deg,
        #7C3AED,
        #6366F1
    ) !important;

    color: #FFFFFF !important;
    font-weight: 800 !important;
    border-radius: 12px;
    border-left: 4px solid #C4B5FD;
    box-shadow: 0 4px 18px rgba(124, 58, 237, 0.45);
    padding: 11px 13px;
}

/* HIGHLIGHTED MENU TEXT */

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {
    color: #FFFFFF !important;
}

/* SMOOTH HOVER EFFECT */

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background-color: rgba(139, 92, 246, 0.25);
    transform: translateX(3px);
}

/* =====================================================
   BUTTONS
===================================================== */

.stButton > button {
    background: linear-gradient(
        135deg,
        #7C3AED,
        #6366F1
    );

    color: white !important;
    border: none;
    border-radius: 12px;
    padding: 10px 22px;
    font-weight: 700;
    transition: 0.3s ease;
}

.stButton > button:hover {
    background: linear-gradient(
        135deg,
        #6D28D9,
        #4F46E5
    );

    transform: translateY(-2px);

    box-shadow: 0 6px 18px rgba(124,58,237,0.35);
}

/* =====================================================
   INPUT FIELDS
===================================================== */

.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    background-color: #211B38 !important;
    color: white !important;
    border: 1px solid #6D5AA8 !important;
    border-radius: 10px !important;
}

/* =====================================================
   SELECT BOX
===================================================== */

.stSelectbox div[data-baseweb="select"] > div,
.stMultiSelect div[data-baseweb="select"] > div {
    background-color: #211B38;
    border: 1px solid #6D5AA8;
    border-radius: 10px;
    color: white;
}

/* =====================================================
   FILE UPLOADER
===================================================== */

[data-testid="stFileUploader"] {
    background: rgba(124,58,237,0.08);
    border: 1px dashed #A78BFA;
    border-radius: 15px;
    padding: 15px;
}

/* =====================================================
   METRIC CARDS
===================================================== */

[data-testid="stMetric"] {
    background: linear-gradient(
        135deg,
        #211B38,
        #30234F
    );

    border: 1px solid rgba(167,139,250,0.3);
    border-radius: 16px;
    padding: 18px;

    box-shadow: 0 5px 18px rgba(0,0,0,0.2);
}

[data-testid="stMetricLabel"] {
    color: #C4B5FD !important;
}

[data-testid="stMetricValue"] {
    color: white !important;
    font-weight: 800;
}

/* =====================================================
   DATAFRAME
===================================================== */

[data-testid="stDataFrame"] {
    border: 1px solid rgba(167,139,250,0.3);
    border-radius: 12px;
}

/* =====================================================
   TABS
===================================================== */

.stTabs [data-baseweb="tab-list"] {
    gap: 10px;
}

.stTabs [data-baseweb="tab"] {
    background-color: #211B38;
    border-radius: 10px;
    color: #E9D5FF;
    padding: 10px 18px;
}

.stTabs [aria-selected="true"] {
    background-color: #6D28D9 !important;
    color: white !important;
}

/* =====================================================
   ALERTS
===================================================== */

[data-testid="stAlert"] {
    border-radius: 12px;
}

/* =====================================================
   WELCOME PAGE DESIGN
===================================================== */

.welcome-container {
    min-height: 65vh;

    display: flex;
    justify-content: center;
    align-items: center;

    text-align: center;

    background: linear-gradient(
        135deg,
        #17132C,
        #312E81,
        #6D28D9
    );

    border: 1px solid #A78BFA;
    border-radius: 25px;

    padding: 45px 25px;
    margin-top: 20px;

    box-shadow: 0 10px 35px rgba(124,58,237,0.25);
}

.welcome-content {
    max-width: 800px;
}

.welcome-tag {
    color: #DDD6FE;
    letter-spacing: 3px;
    font-size: 13px;
    font-weight: bold;
    margin-bottom: 25px;
}

.welcome-title {
    font-size: 48px;
    font-weight: 900;
    color: white;
    margin-bottom: 15px;
}

.welcome-title span {
    color: #C4B5FD;
}

.welcome-subtitle {
    font-size: 20px;
    color: #E9D5FF;
    margin-bottom: 25px;
}

.welcome-divider {
    width: 100px;
    height: 4px;
    background: #C084FC;
    margin: 20px auto;
    border-radius: 10px;
}

.welcome-description {
    color: #E2E8F0;
    font-size: 17px;
    line-height: 1.9;
}

.welcome-features {
    display: flex;
    justify-content: center;
    flex-wrap: wrap;
    gap: 15px;
    margin-top: 30px;
}

.welcome-feature {
    background: rgba(255,255,255,0.10);
    border: 1px solid rgba(255,255,255,0.25);
    border-radius: 12px;
    padding: 12px 18px;
    color: white;
}

.welcome-bottom {
    margin-top: 35px;
    color: #DDD6FE;
    font-size: 13px;
    letter-spacing: 3px;
    font-weight: bold;
}

.welcome-footer {
    text-align: center;
    color: #A78BFA;
    font-size: 12px;
    margin-top: 25px;
    line-height: 1.7;
}

/* ================= DASHBOARD DESIGN ================= */

.dashboard-banner {
    background: linear-gradient(120deg, #1E1B4B, #4C1D95, #7C3AED);
    border: 1px solid rgba(196, 181, 253, 0.4);
    border-radius: 22px;
    padding: 32px;
    margin: 15px 0 28px 0;
    box-shadow: 0 10px 30px rgba(124, 58, 237, 0.22);
}

.dashboard-banner h1 {
    color: #FFFFFF !important;
    font-size: 32px !important;
    font-weight: 750 !important;
    margin-bottom: 12px;
}

.dashboard-banner p {
    color: #E9D5FF !important;
    font-size: 16px;
}

/* FEATURE CARDS */

.feature-card {
    background: linear-gradient(145deg, #211B38, #30234F);
    border: 1px solid rgba(167, 139, 250, 0.3);
    border-radius: 18px;
    padding: 22px;
    min-height: 145px;
    margin-bottom: 18px;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.18);
    transition: all 0.25s ease;
}

.feature-card:hover {
    transform: translateY(-5px);
    border-color: #A78BFA;
    box-shadow: 0 10px 25px rgba(124, 58, 237, 0.2);
}

.feature-card h3 {
    color: #C4B5FD !important;
    font-size: 18px !important;
    font-weight: 650;
}

.feature-card p {
    color: #E2E8F0 !important;
    font-size: 14px;
    line-height: 1.6;
}

/* ================= OVERVIEW METRIC CARDS ================= */

div[data-testid="stMetric"] {
    background: linear-gradient(145deg, #211B38, #38245C);
    border: 1px solid rgba(167, 139, 250, 0.35);
    border-radius: 18px;
    padding: 22px 20px;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.18);
    transition: all 0.25s ease;
}

div[data-testid="stMetric"]:hover {
    transform: translateY(-4px);
    border-color: #A78BFA;
    box-shadow: 0 10px 25px rgba(124, 58, 237, 0.2);
}

div[data-testid="stMetricLabel"] {
    color: #C4B5FD !important;
    font-size: 15px !important;
    font-weight: 600;
}

div[data-testid="stMetricValue"] {
    color: #FFFFFF !important;
    font-size: 30px !important;
    font-weight: 750;
}

/* ================= INTERNSHIP TABLE DESIGN ================= */

div[data-testid="stDataFrame"] {
    border: 1px solid rgba(167, 139, 250, 0.4);
    border-radius: 16px;
    overflow: hidden;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
}

/* TABLE CONTAINER */

div[data-testid="stDataFrame"] > div {
    border-radius: 16px;
}

/* TABLE TOOLBAR */

div[data-testid="stDataFrame"] button {
    color: #C4B5FD !important;
}

/* TABLE BORDER */

div[data-testid="stDataFrame"] iframe {
    border-radius: 16px;
}

/* ================= DASHBOARD HEADINGS ================= */

.stApp h2, .stApp h3 {
    color: #C4B5FD !important;
    font-weight: 700;
}

/* ================= TIP BOX ================= */

div[data-testid="stAlert"] {
    background: linear-gradient(120deg, #211B38, #38245C);
    border: 1px solid rgba(167, 139, 250, 0.4);
    border-radius: 14px;
    color: #E9D5FF !important;
    padding: 16px;
}

/* ================= CAPTIONS ================= */

.stCaption {
    color: #A78BFA !important;
}

</style>
""", unsafe_allow_html=True)





# =========================================================
# 3. SESSION DATA
# =========================================================

if "show_welcome" not in st.session_state:
    st.session_state.show_welcome = True

if "student_profile" not in st.session_state:
    st.session_state.student_profile = {}

if "applications" not in st.session_state:
    st.session_state.applications = []

if "resume_text" not in st.session_state:
    st.session_state.resume_text = ""

if "resume_skills" not in st.session_state:
    st.session_state.resume_skills = []




# =========================================================
# 4. DYNAMIC INTERNSHIP DATABASE
# =========================================================

@st.cache_data(ttl=4 * 24 * 60 * 60)
def load_internships(max_listing_age_days=MAX_LISTING_AGE_DAYS):
    app_id = st.secrets.get("ADZUNA_APP_ID")
    app_key = st.secrets.get("ADZUNA_APP_KEY")
    live_records = []
    source_errors = []

    if not app_id or not app_key:
        source_errors.append("Adzuna (credentials not configured)")
    else:
        adzuna_records, failed_searches = fetch_adzuna_internships(
            app_id,
            app_key,
            max_days_old=max_listing_age_days,
        )
        live_records.extend(adzuna_records)
        source_errors.extend(
            f"Adzuna {search_term} search"
            for search_term in failed_searches
        )

    jobicy_records, jobicy_errors = fetch_jobicy_internships()
    live_records.extend(jobicy_records)
    source_errors.extend(jobicy_errors)

    greenhouse_records, greenhouse_errors = fetch_greenhouse_internships()
    live_records.extend(greenhouse_records)
    source_errors.extend(greenhouse_errors)

    lever_records, lever_errors = fetch_lever_internships()
    live_records.extend(lever_records)
    source_errors.extend(lever_errors)

    return (
        combine_internship_sources(live_records),
        source_errors,
    )




internships, internship_source_errors = load_internships(
    MAX_LISTING_AGE_DAYS
)
internships = filter_recent_internships(internships)
internships = filter_internships_by_core_fields(internships)


def internship_table_view(data):
    table_data = data.drop(
        columns=["Monthly Stipend (INR)", "Salary Range"],
        errors="ignore",
    )
    return hide_unavailable_columns(table_data)


source_counts = internships["Source"].value_counts()
if source_counts.empty:
    st.caption(
        "No recent listings currently meet the required stipend, skills/domain, "
        "location, work-mode, and application-link fields."
    )
else:
    st.caption(
        "Current internship sources: "
        + " | ".join(
            f"{source}: {count}"
            for source, count in source_counts.items()
        )
    )
st.caption(
    f"Showing listings posted within the last {MAX_LISTING_AGE_DAYS} days. "
    "Only listings with a numeric source-stated stipend amount, "
    "skills/domain, location, "
    "and application link are shown. Stipend is displayed as the source reports it. "
    "Unstated work mode is labeled Any; "
    "columns with no available data are hidden. "
    "Application deadlines are shown when provided; otherwise, verify "
    "availability on the application page."
)
employer_boards = [
    f"{company} (Greenhouse)"
    for company, _ in GREENHOUSE_BOARDS
] + [
    f"{company} (Lever)"
    for company, _ in LEVER_SITES
]
st.caption("Direct employer boards checked: " + ", ".join(employer_boards))
st.caption("Adzuna searches India; Jobicy now includes APAC remote internships.")
st.markdown(
    "Browse additional India internship listings on "
    "[Internshala](https://internshala.com/internships/). Its site terms "
    "restrict copying or retransmitting listing content, so listings are "
    "not imported without permission."
)
if internship_source_errors:
    st.warning(
        "Some live internship sources could not be loaded "
        f"({', '.join(internship_source_errors)}). "
        "Available listings from other sources are still shown."
    )


# Convert DataFrame rows into the format
# expected by the recommendation engine

internship_records = []

for _, row in internships.iterrows():

    internship_records.append({

        "title": row["Role"],
        "company": row["Company"],

        "skills": (
            []
            if row["Skills"] == "Not stated by source"
            else [
                skill.strip()
                for skill in str(row["Skills"]).split(",")
                if skill.strip()
            ]
        ),

        "domain": row["Domain"],
        "work_mode": row["Work Mode"],
        "experience_level": row["Experience Level"],
        "eligible_degree": row["Eligible Degree"],
        "eligible_year": row["Eligible Year"],

        "location": row.get("Location", ""),
        "apply_url": row.get("Apply URL", ""),
        "posted_date": row.get("Posted Date", ""),
        "source": row.get("Source", "Not specified")

    })



# =========================================================
# 5. SKILL LIST
# =========================================================

skill_list = [
    "Python", "Java", "C", "C++", "SQL", "Excel",
    "Machine Learning", "Deep Learning", "TensorFlow",
    "PyTorch", "HTML", "CSS", "JavaScript", "React",
    "AWS", "Cloud", "Data Analysis", "Pandas", "NumPy",
    "Power BI", "Tableau", "Communication",
    "Problem Solving", "Natural Language Processing",
    "Artificial Intelligence"
]



# =========================================================
# 6. RESUME FUNCTIONS
# =========================================================

def extract_resume_text(uploaded_file):

    text = ""

    pdf = fitz.open(
        stream=uploaded_file.getvalue(),
        filetype="pdf"
    )

    for page in pdf:
        text += page.get_text()

    pdf.close()

    return text


def extract_skills(text):

    found_skills = []

    for skill in skill_list:

        pattern = r"\b" + re.escape(skill) + r"\b"

        if re.search(pattern, text, re.IGNORECASE):
            found_skills.append(skill)

    return found_skills


def extract_resume_profile(text):

    extracted = {}

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    # EMAIL
    email = re.search(
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b',
        text
    )

    if email:
        extracted["email"] = email.group(0)

    # PHONE NUMBER
    phone = re.search(
        r'(?<!\d)(?:\+91[-\s]?)?[6-9]\d{9}(?!\d)',
        text
    )

    if phone:
        extracted["phone"] = phone.group(0)

    # NAME - first suitable heading line
    for line in lines[:8]:

        if (
            len(line.split()) >= 2
            and len(line) <= 50
            and not re.search(
                r'resume|curriculum vitae|email|phone|mobile|contact',
                line,
                re.IGNORECASE
            )
            and not re.search(r'[@\d]', line)
        ):
            extracted["name"] = line
            break

    # COLLEGE
    for line in lines:

        if re.search(
            r'college|university|institute|engineering college',
            line,
            re.IGNORECASE
        ):
            extracted["college"] = line
            break

    # DEGREE
    degree_patterns = {
        "B.E": r'\bB\.?\s*E\.?\b',
        "B.Tech": r'\bB\.?\s*Tech\b',
        "B.Sc": r'\bB\.?\s*Sc\b',
        "BCA": r'\bBCA\b',
        "MCA": r'\bMCA\b'
    }

    for degree, pattern in degree_patterns.items():

        if re.search(pattern, text, re.IGNORECASE):
            extracted["degree"] = degree
            break

    # BRANCH
    branch_patterns = [
        "Artificial Intelligence and Machine Learning",
        "Computer Science and Engineering",
        "Information Science and Engineering",
        "Electronics and Communication Engineering",
        "Electrical and Electronics Engineering",
        "Mechanical Engineering",
        "Civil Engineering",
        "Data Science"
    ]

    for branch in branch_patterns:

        if re.search(
            re.escape(branch),
            text,
            re.IGNORECASE
        ):
            extracted["branch"] = branch
            break

    # CURRENT YEAR
    year_patterns = {
        "1st Year": r'\b(?:1st|first)\s+year\b',
        "2nd Year": r'\b(?:2nd|second)\s+year\b',
        "3rd Year": r'\b(?:3rd|third)\s+year\b',
        "4th Year": r'\b(?:4th|fourth|final)\s+year\b'
    }

    for year, pattern in year_patterns.items():

        if re.search(pattern, text, re.IGNORECASE):
            extracted["year"] = year
            break

    # CGPA
    cgpa = re.search(
        r'\b(?:CGPA|C\.G\.P\.A)\s*[:=-]?\s*(10(?:\.0+)?|[0-9](?:\.\d{1,2})?)',
        text,
        re.IGNORECASE
    )

    if cgpa:
        value = float(cgpa.group(1))

        if 0 <= value <= 10:
            extracted["cgpa"] = value

    # LOCATION
    location = re.search(
        r'(?:Location|Address|City)\s*[:=-]\s*([^\n]+)',
        text,
        re.IGNORECASE
    )

    if location:
        extracted["location"] = location.group(1).strip()

    # TECHNICAL SKILLS
    extracted["skills"] = extract_skills(text)

    return extracted



# =========================================================
# 7. PDF RECOMMENDATION REPORT
# =========================================================

def generate_recommendation_pdf(recommendations, student_name):

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    story = []

    story.append(
        Paragraph("InternAlign AI", styles["Title"])
    )

    story.append(
        Paragraph(
            "Internship Recommendation Report",
            styles["Heading2"]
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            f"Student Name: {escape(str(student_name or 'Student'))}",
            styles["Normal"]
        )
    )

    story.append(
        Paragraph(
            f"Report Date: {datetime.now().strftime('%d-%m-%Y')}",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "Ranked Internship Recommendations",
            styles["Heading2"]
        )
    )

    table_data = [[
        "Rank", "Internship", "Company", "Match", "Eligibility"
    ]]

    for item in recommendations:

        table_data.append([
            str(item.get("rank", "-")),
            Paragraph(
                escape(str(item.get("title", "N/A"))),
                styles["Normal"]
            ),
            Paragraph(
                escape(str(item.get("company", "N/A"))),
                styles["Normal"]
            ),
            f"{item.get('match_percentage', 0)}%",
            "Eligible" if item.get("eligible", False)
            else "Not Eligible"
        ])

    table = Table(
        table_data,
        colWidths=[35, 125, 115, 65, 100],
        repeatRows=1
    )

    table.setStyle(TableStyle([

        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#5B21B6")),

        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),

        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),

        ("VALIGN", (0, 0), (-1, -1), "TOP"),

        ("PADDING", (0, 0), (-1, -1), 7),

        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EDE9FE")])

    ]))

    story.append(table)
    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "Detailed Recommendation Information",
            styles["Heading2"]
        )
    )

    for item in recommendations:

        story.append(
            Paragraph(
                f"Rank {item.get('rank', '-')} - "
                f"{escape(str(item.get('title', 'Internship')))}",
                styles["Heading3"]
            )
        )

        story.append(
            Paragraph(
                f"Company: {escape(str(item.get('company', 'N/A')))}",
                styles["Normal"]
            )
        )

        story.append(
            Paragraph(
                f"Match Score: {item.get('match_percentage', 0)}%",
                styles["Normal"]
            )
        )

        story.append(
            Paragraph(
                "Eligibility: "
                + (
                    "Eligible"
                    if item.get("eligible", False)
                    else "Not Eligible"
                ),
                styles["Normal"]
            )
        )

        story.append(
            Paragraph(
                "Recommendation Reason: "
                + escape(str(item.get(
                    "recommendation_reason",
                    "Based on your profile."
                ))),
                styles["Normal"]
            )
        )

        story.append(
            Paragraph(
                "Matched Skills: "
                + escape(", ".join(map(
                    str, item.get("matched_skills", [])
                ))),
                styles["Normal"]
            )
        )

        story.append(
            Paragraph(
                "Skills to Improve: "
                + escape(", ".join(map(
                    str, item.get("missing_skills", [])
                ))),
                styles["Normal"]
            )
        )

        story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "Note: Internship listings are sample demonstration "
            "data and are not verified live vacancies. "
            "ML predictions are based on illustrative synthetic training data.",
            styles["Italic"]
        )
    )

    document.build(story)
    buffer.seek(0)

    return buffer.getvalue()



# =========================================================
# 8. PREMIUM WELCOME PAGE
# =========================================================

if st.session_state.show_welcome:

    st.markdown("<br><br>", unsafe_allow_html=True)

    st.markdown(
        "<h1 style='text-align:center; color:#C4B5FD;'>🎓 InternAlign AI</h1>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<h3 style='text-align:center;'>Aligning Students with the Right Internship</h3>",
        unsafe_allow_html=True
    )

    st.markdown("---")

    st.markdown(
        "<h4 style='text-align:center;'>WELCOME TO YOUR CAREER JOURNEY</h4>",
        unsafe_allow_html=True
    )

    st.markdown(
        """
        <p style='text-align:center; font-size:18px;'>
        Discover opportunities that match your skills.<br>
        Identify your skill gaps. Build your future.<br><br>
        Your journey towards the right internship starts here.
        </p>
        """,
        unsafe_allow_html=True
    )

    st.markdown("---")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.info("✨ AI Recommendations")

    with col2:
        st.info("📊 Skill Gap Analysis")

    with col3:
        st.info("🚀 Career Growth")

    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([2, 1, 2])

    with col2:
        if st.button("Get Started 🚀", use_container_width=True):
            st.session_state.show_welcome = False
            st.rerun()

    st.stop()

# =========================================================
# 9. SIDEBAR NAVIGATION
# =========================================================

st.sidebar.markdown("## 🎓 InternAlign AI")

st.sidebar.caption(
    "Aligning Students with the Right Internship"
)

st.sidebar.markdown("---")

pages = [
    "Dashboard",
    "My Profile",
    "Resume Analyzer",
    "Find Internships",
    "AI Recommendations",
    "Skill Gap Analysis",
    "What-if Simulator",
    "AI Career Digital Twin",
    "Project Matching",
    "Learning Roadmap",
    "Interview Preparation",
    "Analytics"
]

page = st.sidebar.radio(
    "Navigation",
    pages,
    index=0,
    key="selected_page",
)

st.sidebar.markdown("---")

# LOGGED-IN USER
st.sidebar.write(
    f"👤 {st.session_state.user_email}"
)

# LOGOUT BUTTON
if st.sidebar.button(
    "🚪 Logout",
    use_container_width=True
):

    st.session_state.supabase_client.auth.sign_out()

    st.session_state.authenticated = False
    st.session_state.profile_loaded = False
    st.session_state.user_id = None
    st.session_state.user_email = None

    st.session_state.student_profile = {}
    st.session_state.applications = []
    st.session_state.resume_text = ""
    st.session_state.resume_skills = []

    st.rerun()

st.sidebar.markdown("---")

st.sidebar.caption(
    "InternAlign AI | Student Project"
)



# =========================================================
# LOAD LOGGED-IN USER PROFILE
# =========================================================

if "profile_loaded" not in st.session_state:

    st.session_state.profile_loaded = False


if not st.session_state.profile_loaded:

    try:

        response = (
            st.session_state.supabase_client
            .table("profiles")
            .select("*")
            .eq("user_id", st.session_state.user_id)
            .execute()
        )

        if response.data:

            st.session_state.student_profile = response.data[0]

        else:

            st.session_state.student_profile = {}

        st.session_state.profile_loaded = True

    except Exception as e:

        st.error(f"Unable to load profile: {e}")
        st.stop()


# Load the profile after fetching it from Supabase

profile = st.session_state.student_profile


# =========================================================
# 10. DASHBOARD
# =========================================================


# =========================================================
# 10. DASHBOARD
# =========================================================

if page == "Dashboard":

    student_name = profile.get("name", "Student")

    st.markdown(f"""
    <div class="dashboard-banner">
        <h1>🎓 Welcome to InternAlign AI</h1>
        <p>Hello, {escape(str(student_name))}!</p>
        <p>Your journey towards finding the right internship starts here.</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("📊 Your Overview")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("💼 Available Internships", len(internships))

    with col2:
        st.metric(
            "👤 Profile Status",
            "Completed" if profile else "Not Created"
        )

    with col3:
        st.metric(
            "📌 Applications",
            len(st.session_state.applications)
        )

    st.markdown("---")
    st.subheader("🚀 Explore InternAlign AI")

    feature_columns = st.columns(3)

    feature_cards = [
        ("👤", "Student Profile",
         "Manage your academic details, skills and career interests."),

        ("📄", "Resume Analyzer",
         "Extract technical skills from your uploaded resume."),

        ("🔍", "Internship Search",
         "Discover internships using search and filters."),

        ("🤖", "AI Recommendations",
         "Find ranked internships based on your profile."),

        ("📊", "Skill Gap Analysis",
         "Identify skills you need to improve."),

        ("🧪", "What-if Simulator",
         "Explore how additional skills affect your match."),

        ("💡", "Project Matching",
         "Discover projects related to your skills."),

        ("🗺️", "Learning Roadmap",
         "Follow structured learning steps."),

        ("🎤", "Interview Preparation",
         "Practice technical interview questions.")
    ]

    for index, feature in enumerate(feature_cards):

        with feature_columns[index % 3]:

            st.markdown(f"""
            <div class="feature-card">
                <h3>{feature[0]} {feature[1]}</h3>
                <p>{feature[2]}</p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    st.subheader("📌 Available Internship Opportunities")

    st.dataframe(
        internship_table_view(internships),
        use_container_width=True,
        hide_index=True
    )
    st.caption(
        "Skills Basis indicates whether skills came from the listing or were "
        "inferred from its title/domain. Listings without a numeric source "
        "stipend are excluded. Stipend currency and period are not converted; "
        "degree/year and deadline details may still "
        "be unavailable from the source."
    )

    live_sources = [
        source
        for source in source_counts.index
        if source.startswith(("Adzuna", "Jobicy", "Greenhouse", "Lever"))
    ]
    if live_sources:
        st.caption(
            f"Listings marked {', '.join(live_sources)} are live search results. "
            "Only listings with a disclosed numeric stipend amount are shown."
        )
    else:
        st.caption("No live internship listings are currently available.")

    st.info(
        "💡 Tip: Complete your student profile and add your skills "
        "to receive better internship recommendations."
    )


# =========================================================
# 11. MY PROFILE
# =========================================================

elif page == "My Profile":

    st.title("👤 Student Profile")
    st.caption("All profile fields are required.")

    with st.form("profile_form"):

        name = st.text_input(
            "Full Name",
            value=profile.get("name", "")
        )

        email = st.text_input(
            "Email",
            value=profile.get("email", "")
        )
        phone = st.text_input(
            "Phone Number",
            value=profile.get("phone", "")
        )

        college = st.text_input(
            "College",
            value=profile.get("college", "")
        )

        degree_options = [
            "Select degree", "B.E", "B.Tech", "B.Sc", "BCA", "MCA",
            "Other"
        ]

        degree = st.selectbox(
            "Degree",
            degree_options,
            index=(
                degree_options.index(profile["degree"])
                if profile.get("degree") in degree_options
                else 0
            )
        )

        branch = st.text_input(
            "Branch",
            value=profile.get("branch", "")
        )

        year_options = [
            "Select current year",
            "1st Year", "2nd Year", "3rd Year", "4th Year"
        ]

        year = st.selectbox(
            "Current Year",
            year_options,
            index=(
                year_options.index(profile["year"])
                if profile.get("year") in year_options
                else 0
            )
        )

        experience_options = [
            "Select experience level",
            "Beginner", "Intermediate", "Advanced"
        ]

        experience_level = st.selectbox(
            "Your Experience Level",
            experience_options,
            index=(
                experience_options.index(
                    profile["experience_level"]
                )
                if profile.get("experience_level")
                in experience_options
                else 0
            )
        )

        cgpa = st.number_input(
            "CGPA",
            min_value=0.0,
            max_value=10.0,
            value=(
                float(profile["cgpa"])
                if profile.get("cgpa") is not None
                else None
            ),
            step=0.1
        )

        location = st.text_input(
            "Preferred Location",
            value=profile.get("location", "")
        )

        work_modes = [
            "Select preferred work mode",
            "Any",
            "Remote",
            "Hybrid",
            "On-site",
        ]

        work_mode = st.selectbox(
            "Preferred Work Mode",
            work_modes,
            index=(
                work_modes.index(profile["work_mode"])
                if profile.get("work_mode") in work_modes
                else 0
            )
        )

        skills = st.multiselect(
            "Your Skills",
            skill_list,
            default=profile.get("skills", [])
        )

        interests = st.multiselect(
            "Career Interests",
            DOMAIN_OPTIONS,
            default=profile.get("interests", [])
        )

        submitted = st.form_submit_button("Save Profile")

        if submitted:

            missing_fields = []
            required_text_fields = {
                "Full Name": name,
                "Email": email,
                "Phone Number": phone,
                "College": college,
                "Branch": branch,
                "Preferred Location": location,
            }
            missing_fields.extend(
                label
                for label, value in required_text_fields.items()
                if not value.strip()
            )

            if degree == "Select degree":
                missing_fields.append("Degree")
            if year == "Select current year":
                missing_fields.append("Current Year")
            if experience_level == "Select experience level":
                missing_fields.append("Experience Level")
            if cgpa is None:
                missing_fields.append("CGPA")
            if work_mode == "Select preferred work mode":
                missing_fields.append("Preferred Work Mode")
            if not skills:
                missing_fields.append("Skills")
            if not interests:
                missing_fields.append("Career Interests")

            if missing_fields:
                st.error(
                    "Complete all required fields before saving: "
                    + ", ".join(missing_fields)
                    + "."
                )

            else:
                try:

                    profile_data = {
                        "user_id": st.session_state.user_id,
                        "name": name.strip(),
                        "email": email.strip(),
                        "phone": phone.strip(),
                        "college": college.strip(),
                        "degree": degree,
                        "branch": branch.strip(),
                        "year": year,
                        "experience_level": experience_level,
                        "cgpa": cgpa,
                        "location": location.strip(),
                        "work_mode": work_mode,
                        "skills": skills,
                        "interests": interests
                    }

                    st.session_state.supabase_client.table(
                        "profiles"
                    ).upsert(
                        profile_data,
                        on_conflict="user_id"
                    ).execute()

                    st.session_state.student_profile = profile_data

                    st.success("Profile saved successfully!")

                except Exception as e:

                    st.error(f"Unable to save profile: {e}")



# =========================================================
# 12. RESUME ANALYZER
# =========================================================

elif page == "Resume Analyzer":

    st.title("📄 Resume Analyzer")

    st.write(
        "Upload your resume in PDF format to identify "
        "your technical skills."
    )

    uploaded_file = st.file_uploader(
        "Upload Resume",
        type=["pdf"]
    )

    if uploaded_file is not None:

        if st.button("Analyze Resume"):

            try:

                resume_text = extract_resume_text(uploaded_file)
                extracted_skills = extract_skills(resume_text)

                st.session_state.resume_text = resume_text
                st.session_state.resume_skills = extracted_skills

                st.success("Resume analyzed successfully!")

            except Exception as e:

                st.error(f"Unable to read resume: {e}")

    if st.session_state.resume_text:

        st.subheader("Detected Skills")

        if st.session_state.resume_skills:

            st.write(st.session_state.resume_skills)

            if st.button("Add Skills to My Profile"):

                profile_skills = profile.get("skills", [])

                updated_skills = list(set(
                    profile_skills + st.session_state.resume_skills
                ))

                profile["skills"] = updated_skills
                st.session_state.student_profile = profile

                st.success("Skills added to your profile!")

        else:

            st.info("No matching skills were detected.")

        with st.expander("View Extracted Resume Text"):
            st.text(st.session_state.resume_text)


# =========================================================
# 13. FIND INTERNSHIPS
# =========================================================

elif page == "Find Internships":

    st.title("🔍 Advanced Internship Search")

    st.write("Find internships based on your preferences.")

    search = st.text_input(
        "Search Company or Internship Role",
        placeholder="Example: Python Developer"
    )

    col1, col2 = st.columns(2)

    with col1:

        selected_domain = st.selectbox(
            "Choose Domain",
            ["All"] + sorted(
                internships["Domain"].dropna().unique().tolist()
            )
        )

    with col2:

        selected_mode = st.selectbox(
            "Choose Work Mode",
            ["All", "Remote", "Hybrid", "On-site", "Any"]
        )

    min_stipend = st.number_input(
        "Minimum disclosed monthly stipend (₹)",
        min_value=0,
        value=0,
        step=1000
    )

    filtered = internships.copy()

    if search:

        filtered = filtered[
            filtered["Company"].str.contains(
                search, case=False, na=False
            )
            |
            filtered["Role"].str.contains(
                search, case=False, na=False
            )
        ]

    if selected_domain != "All":
        filtered = filtered[
            filtered["Domain"] == selected_domain
        ]

    if selected_mode != "All":
        filtered = filtered[
            filtered["Work Mode"] == selected_mode
        ]

    if min_stipend > 0:
        monthly_stipend = pd.to_numeric(
            filtered["Monthly Stipend (INR)"],
            errors="coerce",
        )
        filtered = filtered[monthly_stipend >= min_stipend]

    st.markdown("---")
    st.subheader("Matching Internships")

    st.metric("Internships Found", len(filtered))

    if not filtered.empty:

        st.dataframe(
            internship_table_view(filtered),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning("No matching internships found.")


# =========================================================
# 14. AI RECOMMENDATIONS WITH ML MODEL
# =========================================================

elif page == "AI Recommendations":

    st.title("🤖 AI Internship Recommendations")

    st.write(
        "Discover internships ranked using your skills, "
        "career interests, work preferences and eligibility."
    )

    student_skills = profile.get("skills", [])
    preferred_domain = profile.get("interests", [])
    preferred_work_mode = profile.get("work_mode", "Any")
    student_degree = profile.get("degree", "Any")
    student_year = profile.get("year", "Any")
    experience_level = profile.get("experience_level", "Beginner")

    if not student_skills:

        st.warning(
            "Please add your skills in My Profile "
            "before generating recommendations."
        )

    elif internships.empty:

        st.warning(
            "No current internships meet the required listing details."
        )

    else:

        recommendations = rank_internships(
            student_skills,
            internship_records,
            preferred_domain,
            preferred_work_mode,
            student_degree,
            student_year,
            experience_level
        )

        for index, item in enumerate(recommendations, start=1):

            item["rank"] = index

            item["is_top_match"] = (
                index == 1 and item.get("eligible", False)
            )

            try:

                ml_result = predict_suitability(
                    skill_match=float(
                        item.get("skill_match", 0) or 0
                    ),
                    domain_match=int(
                        float(item.get("domain_match", 0) or 0) > 0
                    ),
                    degree_match=int(
                        bool(item.get("degree_match", False))
                    ),
                    year_match=int(
                        bool(item.get("year_match", False))
                    ),
                    experience_match=int(
                        bool(item.get("experience_match", False))
                    )
                )

                item["ml_prediction"] = ml_result["prediction"]
                item["ml_probability"] = ml_result["probability"]

            except Exception as error:

                item["ml_prediction"] = None
                item["ml_probability"] = None

                st.error(
                    f"ML prediction error for "
                    f"{item.get('title', 'Internship')}: {error}"
                )

        st.subheader("📊 Your Recommendation Summary")

        eligible_count = sum(
            1 for item in recommendations
            if item.get("eligible", False)
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Total Recommendations", len(recommendations))

        with col2:
            st.metric("Eligible Internships", eligible_count)

        with col3:

            top_score = next(
                (
                    item.get("match_percentage", 0)
                    for item in recommendations
                    if item.get("is_top_match", False)
                ),
                None
            )

            st.metric(
                "Top Match Score",
                f"{top_score}%"
                if top_score is not None
                else "N/A"
            )

        st.markdown("---")

        if recommendations:

            pdf_data = generate_recommendation_pdf(
                recommendations,
                profile.get("name", "Student")
            )

            st.download_button(
                label="📥 Download Recommendation Report (PDF)",
                data=pdf_data,
                file_name="InternAlign_AI_Recommendation_Report.pdf",
                mime="application/pdf"
            )

        else:

            st.info("No recommendations available.")

        st.markdown("---")

        top_recommendation = next(
            (
                item for item in recommendations
                if item.get("is_top_match", False)
            ),
            None
        )

        if top_recommendation:

            top_title = escape(str(
                top_recommendation.get("title", "Internship")
            ))

            top_company = escape(str(
                top_recommendation.get("company", "N/A")
            ))

            top_score = max(
                0,
                min(
                    float(
                        top_recommendation.get(
                            "match_percentage", 0
                        )
                    ),
                    100
                )
            )

            st.markdown(f"""
            <div class="top-match-banner">
                <h2>🏆 Your Top Recommended Internship</h2>
                <h3>{top_title}</h3>
                <p>🏢 {top_company}</p>
                <h2>{top_score:.1f}% Match</h2>
                <p>You meet the eligibility requirements!</p>
            </div>
            """, unsafe_allow_html=True)

            st.progress(top_score / 100)

            st.info(
                top_recommendation.get(
                    "recommendation_reason",
                    "Recommended based on your profile."
                )
            )

        else:

            st.warning(
                "No eligible top recommendation found. "
                "Review your profile and eligibility requirements."
            )

        st.markdown("---")
        st.subheader("💼 All Internship Recommendations")

        if not recommendations:
            st.info("No recommendations available.")

        for item in recommendations:

            rank = item.get("rank", "-")
            title = str(item.get("title", "Internship"))
            company = str(item.get("company", "N/A"))

            score = max(
                0,
                min(float(item.get("match_percentage", 0)), 100)
            )

            eligible = item.get("eligible", False)
            is_top_match = item.get("is_top_match", False)

            with st.container(border=True):

                safe_title = escape(title)
                safe_company = escape(company)

                card_heading = (
                    f"🏆 Rank {rank} - {safe_title}"
                    if is_top_match
                    else f"#{rank} - {safe_title}"
                )

                st.markdown(f"""
                <div class="recommendation-header">
                    <h3>{card_heading}</h3>
                    <p>🏢 {safe_company}</p>
                    <div class="match-score">{score:.1f}%</div>
                    <div class="match-label">OVERALL MATCH SCORE</div>
                </div>
                """, unsafe_allow_html=True)

                listing_details = [
                    str(item.get("location", "")).strip(),
                    f"Source: {item.get('source', 'Not specified')}",
                ]
                st.caption(" | ".join(
                    detail for detail in listing_details if detail
                ))
                apply_url = str(item.get("apply_url", "")).strip()
                if apply_url:
                    st.link_button(
                        "View listing / apply",
                        apply_url,
                        use_container_width=True,
                    )

                st.progress(score / 100)

                st.subheader("🧠 Machine Learning Prediction")

                ml_prediction = item.get("ml_prediction")
                ml_probability = item.get("ml_probability")

                if ml_prediction is not None:

                    ml_col1, ml_col2 = st.columns(2)

                    with ml_col1:

                        if ml_prediction == 1:
                            st.success("Prediction: Suitable Internship")
                        else:
                            st.warning("Prediction: Not Suitable Internship")

                    with ml_col2:

                        st.metric(
                            "ML Suitability Probability",
                            f"{ml_probability}%"
                        )

                    st.caption(
                        "Generated using Logistic Regression and "
                        "illustrative synthetic training data. "
                        "This is not a real hiring probability."
                    )

                else:

                    st.warning("ML prediction is currently unavailable.")

                st.subheader("🎯 Eligibility Status")

                if eligible:

                    st.success(
                        item.get(
                            "eligibility_reason",
                            "You are eligible for this internship."
                        )
                    )

                else:

                    st.warning(
                        item.get(
                            "eligibility_reason",
                            "You do not meet all eligibility requirements."
                        )
                    )

                st.subheader("📊 Match Breakdown")

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric(
                        "Skill Match",
                        f"{item.get('skill_match', 0)}%"
                    )

                with col2:
                    st.metric(
                        "Domain Match",
                        f"{item.get('domain_match', 0)}%"
                    )

                with col3:
                    st.metric(
                        "Work Mode Match",
                        f"{item.get('work_mode_match', 0)}%"
                    )

                st.subheader("✅ Your Matched Skills")

                matched_skills = item.get("matched_skills", [])

                if matched_skills:

                    matched_html = "".join(
                        f'<span class="skill-chip">{escape(str(skill))}</span>'
                        for skill in matched_skills
                    )

                    st.markdown(
                        matched_html,
                        unsafe_allow_html=True
                    )

                else:

                    st.info("No matching skills found.")

                st.subheader("📚 Skills You Can Improve")

                missing_skills = item.get("missing_skills", [])

                if missing_skills:

                    missing_html = "".join(
                        f'<span class="missing-chip">{escape(str(skill))}</span>'
                        for skill in missing_skills
                    )

                    st.markdown(
                        missing_html,
                        unsafe_allow_html=True
                    )

                else:

                    st.success("You have all the required skills!")

                st.subheader("💡 Why This Internship?")

                st.info(
                    item.get(
                        "recommendation_reason",
                        "This internship matches your profile."
                    )
                )

                with st.expander("🔍 View Detailed Eligibility"):

                    st.write(
                        "Degree:",
                        "Eligible" if item.get("degree_match", False)
                        else "Not eligible"
                    )

                    st.write(
                        "Engineering Year:",
                        "Eligible" if item.get("year_match", False)
                        else "Not eligible"
                    )

                    st.write(
                        "Experience Level:",
                        "Eligible" if item.get("experience_match", False)
                        else "Not eligible"
                    )


# =========================================================
# 15. SKILL GAP ANALYSIS
# =========================================================

elif page == "Skill Gap Analysis":

    st.title("📊 Skill Gap Analysis")

    student_skills = profile.get("skills", [])

    if not student_skills:

        st.warning("Please add your skills in My Profile.")

    elif internships.empty:

        st.warning(
            "No current internships meet the required listing details."
        )

    else:

        st.write("Your current skills:")
        st.write(student_skills)

        selected_internship = st.selectbox(
            "Choose Internship",
            internships["Role"].tolist()
        )

        selected_row = internships[
            internships["Role"] == selected_internship
        ].iloc[0]

        required_skills = [
            skill.strip()
            for skill in str(selected_row["Skills"]).split(",")
        ]

        result = calculate_match(
            student_skills,
            required_skills
        )

        st.metric(
            "Skill Compatibility",
            f"{result['match_percentage']}%"
        )

        st.subheader("Matched Skills")

        st.write(
            result["matched_skills"]
            if result["matched_skills"]
            else "No matched skills"
        )

        st.subheader("Skills to Learn")

        st.write(
            result["missing_skills"]
            if result["missing_skills"]
            else "You have all required skills!"
        )


# =========================================================
# 16. WHAT-IF SIMULATOR
# =========================================================

elif page == "What-if Simulator":

    st.title("🧪 What-if Skill Simulator")

    student_skills = profile.get("skills", [])

    if not student_skills:

        st.warning("Please add your skills in My Profile.")

    elif internships.empty:

        st.warning(
            "No current internships meet the required listing details."
        )

    else:

        st.write("Select additional skills to simulate.")

        additional_skills = st.multiselect(
            "Add Skills",
            [
                skill for skill in skill_list
                if skill not in student_skills
            ]
        )

        simulated_skills = list(
            set(student_skills + additional_skills)
        )

        selected_internship = st.selectbox(
            "Choose Internship",
            internships["Role"].tolist()
        )

        selected_row = internships[
            internships["Role"] == selected_internship
        ].iloc[0]

        required_skills = [
            skill.strip()
            for skill in str(selected_row["Skills"]).split(",")
        ]

        current_result = calculate_match(
            student_skills,
            required_skills
        )

        future_result = calculate_match(
            simulated_skills,
            required_skills
        )

        col1, col2 = st.columns(2)

        with col1:

            st.metric(
                "Current Match",
                f"{current_result['match_percentage']}%"
            )

        with col2:

            st.metric(
                "Simulated Match",
                f"{future_result['match_percentage']}%",
                delta=round(
                    future_result["match_percentage"]
                    - current_result["match_percentage"],
                    2
                )
            )

        st.write("New skills added:", additional_skills)




# =========================================================
# AI CAREER DIGITAL TWIN
# =========================================================

elif page == "AI Career Digital Twin":

    st.title("🧬 AI Career Digital Twin")

    st.write(
        "Your personal career snapshot based on your "
        "skills and available internship opportunities."
    )

    student_skills = profile.get("skills", [])

    if not student_skills:

        st.warning(
            "Please add your skills in My Profile first."
        )

    else:

        career_twin = build_career_twin(
            student_skills,
            internship_records
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Current Skills",
                career_twin["total_skills"]
            )

        with col2:
            st.metric(
                "Career Readiness",
                f'{career_twin["readiness_score"]}%'
            )

        with col3:
            st.metric(
                "Internships Analyzed",
                career_twin["internships_analyzed"]
            )

        st.divider()

        st.subheader("🌟 Your Current Skills")

        st.write(
            career_twin["current_skills"]
        )

        st.subheader("✅ Your Strong Skills")

        if career_twin["top_matched_skills"]:
            st.write(
                career_twin["top_matched_skills"]
            )
        else:
            st.info("No matching skills found yet.")

        st.subheader("📚 Skills to Develop")

        if career_twin["top_missing_skills"]:
            st.write(
                career_twin["top_missing_skills"]
            )
        else:
            st.success(
                "Your skills match all analyzed internship requirements!"
            )

        st.caption(
            "Readiness is an average skill-match indicator, "
            "not a prediction of hiring success."
        )



# =========================================================
# 17. PROJECT MATCHING
# =========================================================

elif page == "Project Matching":

    st.title("💡 Project Matching")

    project_data = {
        "Python": [
            "Student Management System",
            "Library Management System"
        ],
        "Machine Learning": [
            "Student Performance Prediction",
            "House Price Prediction"
        ],
        "Deep Learning": [
            "Image Classification",
            "Object Detection"
        ],
        "SQL": [
            "Student Database System",
            "Inventory Management"
        ],
        "Web Development": [
            "Portfolio Website",
            "Online Library Website"
        ]
    }

    selected_skill = st.selectbox(
        "Select a skill",
        list(project_data.keys())
    )

    st.subheader("Suggested Projects")

    for project in project_data[selected_skill]:
        st.write("🚀 " + project)


# =========================================================
# 18. LEARNING ROADMAP
# =========================================================

elif page == "Learning Roadmap":

    st.title("🗺️ Learning Roadmap")

    roadmap = {
        "Python": [
            "Python Basics",
            "Variables and Data Types",
            "Loops and Functions",
            "Object-Oriented Programming",
            "Python Projects"
        ],
        "Machine Learning": [
            "Python Fundamentals",
            "NumPy and Pandas",
            "Data Visualization",
            "Machine Learning Algorithms",
            "Model Evaluation"
        ],
        "Deep Learning": [
            "Python Fundamentals",
            "Neural Networks",
            "TensorFlow or PyTorch",
            "CNN and RNN",
            "Deep Learning Projects"
        ],
        "Web Development": [
            "HTML",
            "CSS",
            "JavaScript",
            "React",
            "Build a Website"
        ],
        "SQL": [
            "SQL Basics",
            "SELECT and WHERE",
            "Joins",
            "Subqueries",
            "Database Projects"
        ]
    }

    selected_topic = st.selectbox(
        "Choose Learning Topic",
        list(roadmap.keys())
    )

    st.subheader("Your Learning Steps")

    for index, topic in enumerate(roadmap[selected_topic]):
        st.write(f"{index + 1}. {topic}")




# =========================================================
# 19. INTERVIEW PREPARATION - AI POWERED MCQ
# =========================================================

elif page == "Interview Preparation":

    st.title("🎤 AI Interview Preparation")

    st.write(
        "Generate fresh MCQ questions on any technical topic using AI."
    )

    st.divider()

    # =====================================================
    # 1. TOPIC AND DIFFICULTY
    # =====================================================

    topic = st.text_input(
        "Enter Your Topic",
        value="Python",
        placeholder="Example: Python, Java, SQL, DBMS, Deep Learning..."
    )

    difficulty = st.selectbox(
        "Select Difficulty",
        ["Easy", "Medium", "Hard"]
    )

    number_of_questions = st.selectbox(
        "Number of Questions",
        [5, 10]
    )

    # =====================================================
    # 2. INITIALIZE SESSION STATE
    # =====================================================

    if "ai_quiz_questions" not in st.session_state:
        st.session_state.ai_quiz_questions = []

    if "ai_question_index" not in st.session_state:
        st.session_state.ai_question_index = 0

    if "ai_quiz_score" not in st.session_state:
        st.session_state.ai_quiz_score = 0

    if "ai_answer_checked" not in st.session_state:
        st.session_state.ai_answer_checked = False

    if "ai_quiz_id" not in st.session_state:
        st.session_state.ai_quiz_id = 0

    if "used_ai_questions" not in st.session_state:
        st.session_state.used_ai_questions = []

    # =====================================================
    # 3. GENERATE AI QUIZ
    # =====================================================

    if st.button(
        "✨ Generate AI Quiz",
        use_container_width=True
    ):

        if not topic.strip():

            st.warning("Please enter a topic.")

        else:

            with st.spinner(
                "AI is generating fresh questions. Please wait..."
            ):

                try:

                    # Get previously asked questions
                    previous_questions = (
                        st.session_state.used_ai_questions[-50:]
                    )

                    # AI PROMPT
                    prompt = f"""
Generate exactly {number_of_questions} multiple-choice
questions about the topic: {topic}.

Difficulty: {difficulty}

IMPORTANT:
Do not repeat or rephrase any of these previous questions:

{json.dumps(previous_questions)}

Return ONLY valid JSON in this format:

{{
    "questions": [
        {{
            "question": "Question text",
            "options": [
                "Option A",
                "Option B",
                "Option C",
                "Option D"
            ],
            "correct_answer": "Exact correct option",
            "explanation": "Clear explanation"
        }}
    ]
}}

RULES:

1. Generate exactly {number_of_questions} questions.
2. Generate completely new questions.
3. Do not repeat previous questions.
4. Every question must have exactly four options.
5. Only one option must be correct.
6. correct_answer must exactly match one option.
7. Give a clear explanation for every question.
8. Questions must be relevant to {topic}.
9. Follow the selected difficulty level.
10. Return JSON only.
11. Do not return Python code or Markdown.
"""

                    # CALL OLLAMA AI MODEL
                    response = ollama.chat(
                        model="llama3.2:3b",

                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "You are an expert technical "
                                    "interview question generator. "
                                    "Generate fresh questions and "
                                    "always return valid JSON."
                                )
                            },
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ],

                        format="json",

                        options={
                            "temperature": 0.9
                        }
                    )

                    # CONVERT RESPONSE TO JSON
                    result = json.loads(
                        response["message"]["content"]
                    )

                    questions = result["questions"]

                    # =================================================
                    # 4. VALIDATE GENERATED QUESTIONS
                    # =================================================

                    if len(questions) != number_of_questions:

                        raise ValueError(
                            "AI generated an incorrect number of questions. "
                            "Please try again."
                        )

                    # Normalize previous questions for comparison
                    used_question_set = {
                        " ".join(q.lower().split())
                        for q in previous_questions
                    }

                    new_question_set = set()

                    for q in questions:

                        # Check required fields
                        if not all(
                            key in q
                            for key in [
                                "question",
                                "options",
                                "correct_answer",
                                "explanation"
                            ]
                        ):

                            raise ValueError(
                                "AI generated an incomplete question."
                            )

                        # Check four options
                        if len(q["options"]) != 4:

                            raise ValueError(
                                "A question does not have four options."
                            )

                        # Check correct answer
                        if q["correct_answer"] not in q["options"]:

                            raise ValueError(
                                "Correct answer does not match an option."
                            )

                        # Check duplicate questions
                        normalized_question = " ".join(
                            q["question"].lower().split()
                        )

                        if normalized_question in used_question_set:

                            raise ValueError(
                                "AI repeated an earlier question. "
                                "Click Generate AI Quiz to try again."
                            )

                        if normalized_question in new_question_set:

                            raise ValueError(
                                "AI generated duplicate questions "
                                "in this quiz. Please try again."
                            )

                        new_question_set.add(normalized_question)

                    # =================================================
                    # 5. SAVE QUIZ AND QUESTION HISTORY
                    # =================================================

                    st.session_state.ai_quiz_questions = questions

                    st.session_state.used_ai_questions.extend(
                        [q["question"] for q in questions]
                    )

                    st.session_state.ai_question_index = 0

                    st.session_state.ai_quiz_score = 0

                    st.session_state.ai_answer_checked = False

                    st.session_state.ai_quiz_id += 1

                    st.success("Your new AI quiz is ready!")

                    st.rerun()

                except Exception as e:

                    st.error(
                        f"Unable to generate quiz: {e}"
                    )

    # =====================================================
    # 6. DISPLAY QUIZ
    # =====================================================

    questions = st.session_state.ai_quiz_questions

    if questions:

        index = st.session_state.ai_question_index

        # =================================================
        # CURRENT QUESTION
        # =================================================

        if index < len(questions):

            q = questions[index]

            st.divider()

            st.subheader(
                f"Question {index + 1} of {len(questions)}"
            )

            st.progress(
                (index + 1) / len(questions)
            )

            st.markdown(
                f"### {q['question']}"
            )

            # ANSWER OPTIONS
            selected = st.radio(
                "Choose your answer:",

                q["options"],

                index=None,

                key=(
                    f"ai_answer_"
                    f"{st.session_state.ai_quiz_id}_{index}"
                ),

                disabled=st.session_state.ai_answer_checked
            )

            # =================================================
            # CHECK ANSWER
            # =================================================

            if not st.session_state.ai_answer_checked:

                if st.button(
                    "Check Answer",
                    use_container_width=True
                ):

                    if selected is None:

                        st.warning(
                            "Please select an option."
                        )

                    else:

                        st.session_state.ai_answer_checked = True

                        if selected == q["correct_answer"]:

                            st.session_state.ai_quiz_score += 1

                        st.rerun()

            # =================================================
            # SHOW ANSWER AND EXPLANATION
            # =================================================

            if st.session_state.ai_answer_checked:

                if selected == q["correct_answer"]:

                    st.success("Correct answer! 🎉")

                else:

                    st.error("Incorrect answer.")

                    st.info(
                        f"Correct Answer: {q['correct_answer']}"
                    )

                st.write("**Explanation:**")

                st.write(q["explanation"])

                st.write(
                    f"**Current Score:** "
                    f"{st.session_state.ai_quiz_score}/"
                    f"{index + 1}"
                )

                # NEXT QUESTION
                if st.button(
                    "Next Question ➜",
                    use_container_width=True
                ):

                    st.session_state.ai_question_index += 1

                    st.session_state.ai_answer_checked = False

                    st.rerun()

        # =================================================
        # 7. FINAL QUIZ RESULTS
        # =================================================

        else:

            st.divider()

            st.title("🏆 Quiz Completed!")

            score = st.session_state.ai_quiz_score

            total = len(questions)

            percentage = (score / total) * 100

            col1, col2 = st.columns(2)

            with col1:

                st.metric(
                    "Your Score",
                    f"{score}/{total}"
                )

            with col2:

                st.metric(
                    "Accuracy",
                    f"{percentage:.1f}%"
                )

            st.progress(
                int(percentage)
            )

            if percentage >= 80:

                st.success(
                    "Excellent performance! 🌟"
                )

            elif percentage >= 50:

                st.info(
                    "Good work! Keep practising."
                )

            else:

                st.warning(
                    "Keep learning and try again!"
                )

            st.divider()

            st.write(
                "Your next quiz will generate fresh questions."
            )

            if st.button(
                "🔄 Generate Another Quiz",
                use_container_width=True
            ):

                st.session_state.ai_quiz_questions = []

                st.session_state.ai_question_index = 0

                st.session_state.ai_quiz_score = 0

                st.session_state.ai_answer_checked = False

                st.rerun()





# =========================================================
# 21. ANALYTICS DASHBOARD
# =========================================================

elif page == "Analytics":

    st.title("📈 Analytics Dashboard")

    # =====================================================
    # 1. SUMMARY CARDS
    # =====================================================

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Total Internships",
            len(internships)
        )

    with col2:
        st.metric(
            "Total Applications",
            len(st.session_state.applications)
        )

    with col3:
        st.metric(
            "Available Domains",
            internships["Domain"].nunique()
        )

    st.markdown("---")

    # =====================================================
    # 2. INTERNSHIPS BY DOMAIN
    # =====================================================

    st.subheader("📊 Internships by Domain")

    domain_counts = (
        internships["Domain"]
        .value_counts()
        .reset_index()
    )

    domain_counts.columns = ["Domain", "Count"]

    fig = px.bar(
        domain_counts,
        x="Domain",
        y="Count",
        title="Internships by Domain",
        color="Domain",
        color_discrete_sequence=[
            "#A855F7",
            "#06B6D4",
            "#F59E0B",
            "#22C55E",
            "#EC4899"
        ],
        text="Count"
    )

    fig.update_layout(
        paper_bgcolor="#11172B",
        plot_bgcolor="#11172B",
        font=dict(
            color="#FFFFFF",
            size=13
        ),
        title_font=dict(
            color="#C4B5FD",
            size=20
        ),
        legend=dict(
            font=dict(color="#FFFFFF")
        ),
        xaxis=dict(
            title="Domain",
            title_font=dict(color="#C4B5FD"),
            tickfont=dict(color="#FFFFFF"),
            gridcolor="#374151"
        ),
        yaxis=dict(
            title="Number of Internships",
            title_font=dict(color="#C4B5FD"),
            tickfont=dict(color="#FFFFFF"),
            gridcolor="#374151"
        )
    )

    fig.update_traces(
        marker_line_width=1,
        opacity=0.95,
        textposition="outside",
        textfont=dict(
            color="#FFFFFF",
            size=13
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # =====================================================
    # 3. INTERNSHIPS BY WORK MODE
    # =====================================================

    st.subheader("🌐 Internships by Work Mode")

    mode_counts = (
        internships["Work Mode"]
        .value_counts()
        .reset_index()
    )

    mode_counts.columns = ["Work Mode", "Count"]

    fig2 = px.pie(
        mode_counts,
        names="Work Mode",
        values="Count",
        title="Work Mode Distribution",
        color_discrete_sequence=[
            "#A855F7",
            "#06B6D4",
            "#F59E0B"
        ],
        hole=0.45
    )

    fig2.update_layout(
        paper_bgcolor="#11172B",
        plot_bgcolor="#11172B",
        font=dict(
            color="#FFFFFF",
            size=13
        ),
        title_font=dict(
            color="#C4B5FD",
            size=20
        ),
        legend=dict(
            font=dict(color="#FFFFFF")
        )
    )

    fig2.update_traces(
        textposition="inside",
        textinfo="percent+label",
        textfont=dict(
            color="#FFFFFF",
            size=13
        ),
        marker=dict(
            line=dict(
                color="#11172B",
                width=2
            )
        )
    )

    st.plotly_chart(
        fig2,
        use_container_width=True
    )

    # =====================================================
    # 4. APPLICATION STATUS
    # =====================================================

    st.subheader("📋 Application Status")

    if st.session_state.applications:

        application_df = pd.DataFrame(
            st.session_state.applications
        )

        status_counts = (
            application_df["Status"]
            .value_counts()
            .reset_index()
        )

        status_counts.columns = [
            "Status",
            "Count"
        ]

        fig3 = px.bar(
            status_counts,
            x="Status",
            y="Count",
            title="Application Status Distribution",
            color="Status",
            color_discrete_sequence=[
                "#A855F7",
                "#06B6D4",
                "#F59E0B",
                "#22C55E",
                "#EC4899"
            ],
            text="Count"
        )

        fig3.update_layout(
            paper_bgcolor="#11172B",
            plot_bgcolor="#11172B",
            font=dict(
                color="#FFFFFF",
                size=13
            ),
            title_font=dict(
                color="#C4B5FD",
                size=20
            ),
            legend=dict(
                font=dict(color="#FFFFFF")
            ),
            xaxis=dict(
                tickfont=dict(color="#FFFFFF"),
                gridcolor="#374151"
            ),
            yaxis=dict(
                tickfont=dict(color="#FFFFFF"),
                gridcolor="#374151"
            )
        )

        fig3.update_traces(
            textposition="outside",
            textfont=dict(
                color="#FFFFFF",
                size=13
            )
        )

        st.plotly_chart(
            fig3,
            use_container_width=True
        )

    else:

        st.info(
            "No applications available for analytics yet. "
            "Add internship applications to view statistics."
        )
