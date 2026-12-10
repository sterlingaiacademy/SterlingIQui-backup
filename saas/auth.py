"""Login, registration, email verification, password reset, logout."""

from __future__ import annotations

from flask import (Blueprint, current_app, flash, jsonify, redirect, render_template, request,
                   session, url_for)
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from saas import mailer
from saas.models import Institution, User, db, utcnow
from saas.permissions import MANAGE_PLATFORM, role_label
from saas.security import (audit, client_ip, find_auth_token, find_invitation, issue_auth_token,
                           normalise_email, password_problem, rate_limited, valid_email)

bp = Blueprint("auth", __name__)

# Used so a login for an unknown email takes as long as one for a real account.
_DUMMY_HASH = generate_password_hash("not-a-real-password-0")


def external_url(endpoint: str, **values) -> str:
    base = current_app.config.get("APP_BASE_URL")
    if base:
        return base + url_for(endpoint, **values)
    return url_for(endpoint, _external=True, **values)


def home_for(user) -> str:
    return url_for("platform_admin.index") if user.has_permission(MANAGE_PLATFORM) else "/"


def _start_session(user, remember: bool) -> None:
    # New session on login (prevents session fixation); keep nothing from before.
    session.clear()
    login_user(user, remember=remember)
    session.permanent = True
    user.last_login_at = utcnow()


def _safe_next() -> str | None:
    from saas import _safe_next as check

    return check(request.values.get("next"))


def _normalise_code(code: str) -> str:
    return "".join(ch for ch in (code or "").upper() if ch.isalnum() or ch == "-").strip("-")


def find_institution_by_code(code: str) -> Institution | None:
    norm = _normalise_code(code)
    if not norm:
        return None
    inst = Institution.query.filter(db.func.upper(Institution.join_code) == norm).first()
    if inst is None and "-" not in norm and len(norm) > 6:  # typed without the dash
        inst = Institution.query.filter(db.func.replace(db.func.upper(Institution.join_code), "-", "") == norm).first()
    return inst


# ---------------------------------------------------------------- login / logout

@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(_safe_next() or home_for(current_user))

    email = ""
    error = None
    unverified_email = None
    if request.method == "POST":
        email = normalise_email(request.form.get("email"))
        password = request.form.get("password") or ""
        remember = request.form.get("remember") == "on"
        ip = client_ip()
        if rate_limited(f"login-ip:{ip}", 30, 900) or rate_limited(f"login-email:{email}", 8, 900):
            error = "Too many attempts. Please wait 15 minutes and try again, or reset your password."
        elif not email or not password:
            error = "Please enter your email and password."
        else:
            user = User.query.filter_by(email=email).first()
            ok = user.check_password(password) if user else check_password_hash(_DUMMY_HASH, password)
            if not user or not ok:
                error = "That email and password don't match. Please check and try again."
                if user:
                    audit("login.failed", actor=user, target=email)
                    db.session.commit()
            elif not user.active:
                error = "This account has been switched off. Please contact your college admin."
            elif user.institution_id is not None and (user.institution is None or not user.institution.is_active):
                error = "Your college's account is paused. Please contact your college admin or STERLING IQ support."
            elif not user.email_verified:
                unverified_email = user.email
                error = "Please confirm your email first. We sent you a link when you signed up."
            else:
                _start_session(user, remember)
                audit("login", actor=user, target=user.email)
                db.session.commit()
                return redirect(_safe_next() or home_for(user))

    return render_template("auth/login.html", email=email, error=error, unverified_email=unverified_email,
                           next=_safe_next() or "")


@bp.route("/logout", methods=["POST"])
def logout():
    if current_user.is_authenticated:
        audit("logout", actor=current_user)
        db.session.commit()
    logout_user()
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))


# ---------------------------------------------------------------- registration

@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(home_for(current_user))

    invite_token = (request.values.get("invite") or "").strip()
    invitation = find_invitation(invite_token) if invite_token else None
    if invite_token and invitation is None:
        return render_template("auth/message.html", title="Invitation expired",
                               heading="This invitation link has expired or was already used",
                               message="Ask your college admin to send you a new invitation, or sign up with your college's join code.",
                               action_url=url_for("auth.register"), action_text="Sign up with a join code"), 410

    form = {
        "full_name": (request.form.get("full_name") or "").strip(),
        "email": invitation.email if invitation else normalise_email(request.form.get("email")),
        "join_code": (request.values.get("code") or request.form.get("join_code") or "").strip(),
    }
    errors: dict[str, str] = {}

    if request.method == "POST":
        password = request.form.get("password") or ""
        if rate_limited(f"register-ip:{client_ip()}", 10, 3600):
            errors["form"] = "Too many sign-ups from this network. Please try again in an hour."
        institution = invitation.institution if invitation else find_institution_by_code(form["join_code"])

        if len(form["full_name"]) < 2 or len(form["full_name"]) > 160:
            errors["full_name"] = "Please enter your full name."
        if not valid_email(form["email"]):
            errors["email"] = "Please enter a valid email address, like name@college.edu.in."
        if not invitation:
            if not form["join_code"]:
                errors["join_code"] = "Please enter the join code your college admin gave you."
            elif institution is None:
                errors["join_code"] = "We couldn't find a college with that code. Please check it with your college admin."
        if institution is not None and not institution.is_active:
            errors["join_code"] = "This college's account is paused. Please contact your college admin."
        if institution is not None and not invitation and "email" not in errors and not institution.email_allowed(form["email"]):
            allowed = ", ".join("@" + d for d in institution.domain_list())
            errors["email"] = f"{institution.name} only accepts college email addresses ({allowed})."
        problem = password_problem(password, form["email"], form["full_name"])
        if problem:
            errors["password"] = problem
        if "email" not in errors and User.query.filter_by(email=form["email"]).first():
            errors["email"] = "An account with this email already exists. Please log in, or use 'Forgot password'."

        if not errors:
            user = User(
                institution_id=institution.id,
                email=form["email"],
                full_name=form["full_name"],
                role=invitation.role if invitation else "teacher",
                email_verified_at=utcnow() if invitation else None,  # the invite link proved the email
                preferences={},
            )
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            if invitation:
                invitation.accepted_at = utcnow()
                audit("user.joined_by_invite", actor=user, target=user.email, detail=role_label(user.role))
                db.session.commit()
                _start_session(user, remember=False)
                db.session.commit()
                flash(f"Welcome to {institution.name}! Your account is ready.", "success")
                return redirect(home_for(user))

            raw = issue_auth_token(user, "verify_email")
            audit("user.registered", actor=user, target=user.email, detail="join code")
            db.session.commit()
            mailer.send_verification(user, external_url("auth.verify_email", token=raw))
            return render_template("auth/check_email.html", email=user.email, college=institution.name)

    return render_template("auth/register.html", form=form, errors=errors, invitation=invitation,
                           invite_token=invite_token if invitation else "",
                           invite_role=role_label(invitation.role) if invitation else "")


@bp.route("/register/check-code")
def check_code():
    """Live hint on the sign-up form: which college a join code belongs to."""
    if rate_limited(f"code-ip:{client_ip()}", 60, 600):
        return jsonify({"ok": False, "message": "Too many tries. Please wait a few minutes."}), 429
    inst = find_institution_by_code(request.args.get("code", ""))
    if inst is None or not inst.is_active:
        return jsonify({"ok": False})
    domains = inst.domain_list()
    return jsonify({"ok": True, "college": inst.name, "domains": domains})


# ---------------------------------------------------------------- email verification

@bp.route("/verify-email/<token>")
def verify_email(token: str):
    tok = find_auth_token(token, "verify_email")
    if tok is None:
        return render_template("auth/message.html", title="Link expired", heading="This confirmation link has expired",
                               message="Links work for 48 hours and only once. Log in with your email and password and we'll offer to send a new one.",
                               action_url=url_for("auth.login"), action_text="Go to log in"), 410
    user = tok.user
    tok.used_at = utcnow()
    if not user.email_verified:
        user.email_verified_at = utcnow()
        audit("user.email_verified", actor=user, target=user.email)
    db.session.commit()
    if user.active and (user.institution is None or user.institution.is_active):
        _start_session(user, remember=False)
        db.session.commit()
        flash("Your email is confirmed. Welcome to STERLING IQ!", "success")
        return redirect(home_for(user))
    flash("Your email is confirmed.", "success")
    return redirect(url_for("auth.login"))


@bp.route("/resend-verification", methods=["POST"])
def resend_verification():
    email = normalise_email(request.form.get("email"))
    if not rate_limited(f"resend:{email}", 3, 3600) and not rate_limited(f"resend-ip:{client_ip()}", 10, 3600):
        user = User.query.filter_by(email=email).first()
        if user and not user.email_verified and user.active:
            raw = issue_auth_token(user, "verify_email")
            db.session.commit()
            mailer.send_verification(user, external_url("auth.verify_email", token=raw))
    return render_template("auth/check_email.html", email=email, college=None, resent=True)


# ---------------------------------------------------------------- password reset

@bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    sent = False
    email = ""
    if request.method == "POST":
        email = normalise_email(request.form.get("email"))
        sent = True  # same answer whether or not the account exists
        if valid_email(email) and not rate_limited(f"forgot:{email}", 3, 3600) and not rate_limited(f"forgot-ip:{client_ip()}", 15, 3600):
            user = User.query.filter_by(email=email).first()
            if user and user.active:
                raw = issue_auth_token(user, "reset_password")
                audit("password.reset_requested", actor=user, target=user.email)
                db.session.commit()
                mailer.send_password_reset(user, external_url("auth.reset_password", token=raw))
    return render_template("auth/forgot.html", sent=sent, email=email)


@bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token: str):
    tok = find_auth_token(token, "reset_password")
    if tok is None:
        return render_template("auth/message.html", title="Link expired", heading="This reset link has expired",
                               message="Reset links work for 1 hour and only once. Please ask for a new one.",
                               action_url=url_for("auth.forgot_password"), action_text="Send a new link"), 410
    error = None
    if request.method == "POST":
        password = request.form.get("password") or ""
        user = tok.user
        error = password_problem(password, user.email, user.full_name)
        if not error:
            user.set_password(password)
            user.session_version += 1        # signs out every other device
            if not user.email_verified:
                user.email_verified_at = utcnow()  # they proved they own the inbox
            tok.used_at = utcnow()
            audit("password.reset", actor=user, target=user.email)
            db.session.commit()
            logout_user()
            session.clear()
            flash("Your password has been changed. Please log in with your new password.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/reset.html", error=error, token=token)


@bp.route("/account/password", methods=["GET", "POST"])
@login_required
def change_password():
    error = None
    if request.method == "POST":
        current = request.form.get("current_password") or ""
        new = request.form.get("password") or ""
        if rate_limited(f"chpw:{current_user.id}", 8, 900):
            error = "Too many attempts. Please wait 15 minutes."
        elif not current_user.check_password(current):
            error = "Your current password is not correct."
        else:
            error = password_problem(new, current_user.email, current_user.full_name)
        if not error:
            user = current_user._get_current_object()
            user.set_password(new)
            user.session_version += 1
            audit("password.changed", actor=user)
            db.session.commit()
            _start_session(user, remember=False)  # keep this device signed in, sign out the others
            db.session.commit()
            flash("Password changed. You've been signed out on your other devices.", "success")
            return redirect(url_for("account.settings"))
    return render_template("auth/change_password.html", error=error)
