"""End-to-end tests for accounts, roles and college (tenant) isolation.

Run:  .venv-mac/bin/python -m unittest discover -s tests -v
Uses a throwaway SQLite database; never touches instance/sterling.db.
"""

import os
import re
import sys
import tempfile
import unittest

_TMP = tempfile.mkdtemp(prefix="sterling-test-")
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(_TMP, "test.db")
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production"
os.environ.pop("SMTP_HOST", None)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask_migrate import upgrade  # noqa: E402

import app as app_module  # noqa: E402
from saas import mailer  # noqa: E402
from saas.models import Institution, User, WorkItem, db, new_join_code, utcnow  # noqa: E402
from saas.security import reset_rate_limits  # noqa: E402

from flask import g  # noqa: E402
from flask.testing import FlaskClient  # noqa: E402

app = app_module.app
app.config.update(TESTING=True, RATELIMIT_DISABLED=True, SERVER_NAME="localhost")


class IsolatedClient(FlaskClient):
    """The tests hold one app context open, which Flask reuses for every request, so the
    logged-in user cached on `g` would leak between simulated browsers. A real server
    gets a fresh context per request; clear the cache here to behave the same way."""

    def open(self, *args, **kwargs):
        g.pop("_login_user", None)
        try:
            return super().open(*args, **kwargs)
        finally:
            g.pop("_login_user", None)


app.test_client_class = IsolatedClient

PW = "Sterling-test-123"


def make_college(name, domains=""):
    inst = Institution(name=name, slug=re.sub(r"\W+", "-", name.lower()), join_code=new_join_code(name),
                       allowed_email_domains=domains, settings={"hidden_tools": [], "indian_default": True})
    db.session.add(inst)
    db.session.commit()
    return inst


def make_user(inst, email, role="teacher", verified=True, name="Test Person"):
    u = User(institution_id=inst.id if inst else None, email=email, full_name=name, role=role,
             email_verified_at=utcnow() if verified else None, preferences={})
    u.set_password(PW)
    db.session.add(u)
    db.session.commit()
    return u


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with app.app_context():
            upgrade()  # real migrations, so the tests also prove they work

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        for table in reversed(db.metadata.sorted_tables):
            db.session.execute(table.delete())
        db.session.commit()
        mailer.OUTBOX.clear()
        reset_rate_limits()
        self.a = make_college("Alpha College")
        self.b = make_college("Beta College")
        self.a_admin = make_user(self.a, "admin@alpha.test", "college_admin", name="Alpha Admin")
        self.a_teacher = make_user(self.a, "teacher@alpha.test", name="Alpha Teacher")
        self.b_admin = make_user(self.b, "admin@beta.test", "college_admin", name="Beta Admin")
        self.b_teacher = make_user(self.b, "teacher@beta.test", name="Beta Teacher")
        self.root = make_user(None, "root@platform.test", "super_admin", name="Platform Root")

    def tearDown(self):
        db.session.remove()
        self.ctx.pop()

    # helpers
    def client_for(self, email=None, password=PW):
        c = app.test_client()
        if email:
            r = self.post(c, "/login", {"email": email, "password": password})
            self.assertEqual(r.status_code, 302, f"login failed for {email}")
        return c

    def token(self, c):
        c.get("/login")
        with c.session_transaction() as s:
            return s.get("_csrf")

    def post(self, c, url, data=None, **kw):
        data = dict(data or {})
        tok = self.token(c) if url in ("/login", "/register", "/forgot-password") or url.startswith("/reset-password") else None
        if tok is None:
            with c.session_transaction() as s:
                tok = s.get("_csrf")
            if tok is None:
                c.get("/setup")
                with c.session_transaction() as s:
                    tok = s.get("_csrf")
        data["csrf_token"] = tok
        return c.post(url, data=data, **kw)

    def api(self, c, method, url, json=None):
        with c.session_transaction() as s:
            tok = s.get("_csrf")
        if tok is None:
            c.get("/setup")
            with c.session_transaction() as s:
                tok = s.get("_csrf")
        return c.open(url, method=method, json=json, headers={"X-CSRF-Token": tok})


class LoginWall(Base):
    def test_pages_redirect_to_login(self):
        c = app.test_client()
        for path in ["/", "/cia-setter", "/platform", "/my-work", "/setup", "/admin/", "/platform-admin/"]:
            r = c.get(path)
            self.assertEqual(r.status_code, 302, path)
            self.assertIn("/login", r.headers["Location"])

    def test_api_returns_401(self):
        c = app.test_client()
        for path in ["/api/work", "/api/platform/kb", "/api/me", "/api/cia-setter/status"]:
            self.assertEqual(c.get(path).status_code, 401, path)

    def test_public_pages_open(self):
        c = app.test_client()
        for path in ["/login", "/register", "/forgot-password", "/healthz"]:
            self.assertEqual(c.get(path).status_code, 200, path)

    def test_csrf_required(self):
        c = self.client_for("teacher@alpha.test")
        r = c.post("/api/work", json={"tool": "cia", "title": "x"})
        self.assertEqual(r.status_code, 400)
        r = app.test_client().post("/login", data={"email": "teacher@alpha.test", "password": PW})
        self.assertNotIn("/", r.headers.get("Location", "x").replace("/login", ""))  # bounced, not logged in


class Login(Base):
    def test_login_and_logout(self):
        c = self.client_for("teacher@alpha.test")
        self.assertEqual(c.get("/").status_code, 200)
        self.assertEqual(c.get("/api/me").json["college"], "Alpha College")
        self.post(c, "/logout")
        self.assertEqual(c.get("/").status_code, 302)

    def test_wrong_password(self):
        c = app.test_client()
        r = self.post(c, "/login", {"email": "teacher@alpha.test", "password": "nope-12345"})
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"don&#39;t match", r.data)

    def test_unverified_cannot_log_in(self):
        make_user(self.a, "new@alpha.test", verified=False)
        r = self.post(app.test_client(), "/login", {"email": "new@alpha.test", "password": PW})
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"confirm your email", r.data)

    def test_super_admin_lands_on_platform_admin(self):
        r = self.post(app.test_client(), "/login", {"email": "root@platform.test", "password": PW})
        self.assertIn("/platform-admin/", r.headers["Location"])

    def test_open_redirect_blocked(self):
        r = self.post(app.test_client(), "/login", {"email": "teacher@alpha.test", "password": PW, "next": "//evil.example/x"})
        self.assertEqual(r.headers["Location"], "/")

    def test_rate_limit(self):
        app.config["RATELIMIT_DISABLED"] = False
        try:
            c = app.test_client()
            for _ in range(8):
                self.post(c, "/login", {"email": "teacher@alpha.test", "password": "wrong-pass-1"})
            r = self.post(c, "/login", {"email": "teacher@alpha.test", "password": PW})
            self.assertIn(b"Too many attempts", r.data)
        finally:
            app.config["RATELIMIT_DISABLED"] = True

    def test_password_is_hashed(self):
        self.assertTrue(self.a_teacher.password_hash.startswith("scrypt:"))
        self.assertNotIn(PW, self.a_teacher.password_hash)


class Registration(Base):
    def test_join_code_then_verify(self):
        c = app.test_client()
        r = self.post(c, "/register", {"full_name": "Neha Shah", "email": "neha@alpha.test", "password": "Teach-ing-2026",
                                       "join_code": self.a.join_code.lower()})
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Check your email", r.data)
        user = User.query.filter_by(email="neha@alpha.test").one()
        self.assertEqual((user.institution_id, user.role, user.email_verified), (self.a.id, "teacher", False))
        link = mailer.OUTBOX[-1]["link"]
        r = c.get(link.replace("http://localhost", ""))
        self.assertEqual(r.status_code, 302)
        db.session.refresh(user)
        self.assertTrue(user.email_verified)
        self.assertEqual(c.get("/api/me").json["email"], "neha@alpha.test")  # logged in by the link
        self.assertEqual(c.get(link.replace("http://localhost", "")).status_code, 410)  # single use

    def test_bad_code_and_weak_password(self):
        r = self.post(app.test_client(), "/register", {"full_name": "X Y", "email": "x@y.test", "password": "short", "join_code": "NOPE-123456"})
        self.assertIn(b"couldn&#39;t find a college", r.data)
        self.assertIn(b"at least 8 characters", r.data)
        self.assertIsNone(User.query.filter_by(email="x@y.test").first())

    def test_domain_restriction(self):
        self.a.allowed_email_domains = "alpha.edu.in"
        db.session.commit()
        r = self.post(app.test_client(), "/register", {"full_name": "Out Sider", "email": "out@gmail.com", "password": "Teach-ing-2026", "join_code": self.a.join_code})
        self.assertIn(b"only accepts college email", r.data)
        r = self.post(app.test_client(), "/register", {"full_name": "In Sider", "email": "in@alpha.edu.in", "password": "Teach-ing-2026", "join_code": self.a.join_code})
        self.assertIn(b"Check your email", r.data)

    def test_duplicate_email(self):
        r = self.post(app.test_client(), "/register", {"full_name": "Dup", "email": "teacher@beta.test", "password": "Teach-ing-2026", "join_code": self.a.join_code})
        self.assertIn(b"already exists", r.data)

    def test_invite_link_sets_role_and_college(self):
        admin = self.client_for("admin@alpha.test")
        self.post(admin, "/admin/invite", {"email": "hod@alpha.test", "role": "college_admin"})
        link = mailer.OUTBOX[-1]["link"].replace("http://localhost", "")
        token = link.split("invite=")[1]
        c = app.test_client()
        self.assertIn(b"Join Alpha College", c.get(link).data)
        r = self.post(c, "/register", {"invite": token, "full_name": "Head Of Dept", "password": "Teach-ing-2026",
                                       "email": "attacker@evil.test", "join_code": self.b.join_code})
        self.assertEqual(r.status_code, 302)
        u = User.query.filter_by(email="hod@alpha.test").one()  # email comes from the invite, not the form
        self.assertEqual((u.institution_id, u.role, u.email_verified), (self.a.id, "college_admin", True))
        self.assertIsNone(User.query.filter_by(email="attacker@evil.test").first())
        self.assertEqual(app.test_client().get(link).status_code, 410)  # used

    def test_suspended_college_cannot_register_or_log_in(self):
        c = self.client_for("teacher@alpha.test")
        self.a.status = "suspended"
        db.session.commit()
        self.assertEqual(c.get("/").status_code, 302)  # kicked out mid-session
        r = self.post(app.test_client(), "/login", {"email": "teacher@alpha.test", "password": PW})
        self.assertIn(b"paused", r.data)


class PasswordReset(Base):
    def test_reset_flow_signs_out_other_sessions(self):
        other_device = self.client_for("teacher@alpha.test")
        c = app.test_client()
        r = self.post(c, "/forgot-password", {"email": "teacher@alpha.test"})
        self.assertIn(b"If <strong>teacher@alpha.test</strong> has", r.data)
        link = mailer.OUTBOX[-1]["link"].replace("http://localhost", "")
        r = self.post(c, link, {"password": "Brand-new-pass-9"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(other_device.get("/api/me").status_code, 401)  # old session is dead
        self.assertEqual(self.post(app.test_client(), "/login", {"email": "teacher@alpha.test", "password": PW}).status_code, 200)
        self.client_for("teacher@alpha.test", "Brand-new-pass-9")
        self.assertEqual(self.post(c, link, {"password": "Another-pass-10"}).status_code, 410)  # single use

    def test_unknown_email_gets_same_answer(self):
        r = self.post(app.test_client(), "/forgot-password", {"email": "nobody@nowhere.test"})
        self.assertIn(b"If <strong>nobody@nowhere.test</strong> has", r.data)
        self.assertEqual(mailer.OUTBOX, [])


class TenantIsolation(Base):
    def test_work_items_private_to_author(self):
        a = self.client_for("teacher@alpha.test")
        r = self.api(a, "POST", "/api/work", {"id": "wshared1", "tool": "cia", "title": "Alpha secret paper", "state": {"x": 1}})
        self.assertEqual(r.status_code, 200)
        self.assertEqual([i["title"] for i in a.get("/api/work").json["items"]], ["Alpha secret paper"])

        for email in ["teacher@beta.test", "admin@beta.test", "admin@alpha.test"]:
            other = self.client_for(email)
            self.assertEqual(other.get("/api/work").json["items"], [], email)
            self.assertEqual(other.get("/api/work/wshared1").status_code, 404, email)
            self.assertEqual(self.api(other, "DELETE", "/api/work/wshared1").status_code, 404, email)
            # Saving with the same id creates their own item; it never overwrites Alpha's.
            self.api(other, "POST", "/api/work", {"id": "wshared1", "tool": "cia", "title": f"{email} copy"})
        self.assertEqual(a.get("/api/work/wshared1").json["title"], "Alpha secret paper")
        self.assertEqual(WorkItem.query.filter_by(public_id="wshared1").count(), 4)

    def test_syllabus_documents_per_college(self):
        from io import BytesIO
        a = self.client_for("teacher@alpha.test")
        a.get("/setup")
        with a.session_transaction() as s:
            tok = s["_csrf"]
        r = a.post("/api/platform/kb", data={"file": (BytesIO(b"Alpha syllabus: unit 1 zebra accounting"), "alpha.txt"), "doc_type": "syllabus"},
                   headers={"X-CSRF-Token": tok}, content_type="multipart/form-data")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual([d["name"] for d in a.get("/api/platform/kb").json["documents"]], ["alpha.txt"])
        b = self.client_for("teacher@beta.test")
        self.assertEqual(b.get("/api/platform/kb").json["documents"], [])
        # The AI retrieval layer also only sees the caller's college.
        from platform_core import rag_store
        self.assertTrue(rag_store.retrieve_relevant_chunks("zebra accounting", tenant=f"inst:{self.a.id}"))
        self.assertEqual(rag_store.retrieve_relevant_chunks("zebra accounting", tenant=f"inst:{self.b.id}"), [])
        rag_store.forget_tenant(f"inst:{self.a.id}")  # after a restart, it reloads from the database
        self.assertTrue(rag_store.retrieve_relevant_chunks("zebra accounting", tenant=f"inst:{self.a.id}"))
        # Beta's "clear" cannot remove Alpha's documents.
        self.api(b, "POST", "/api/platform/kb/clear")
        self.assertEqual(len(a.get("/api/platform/kb").json["documents"]), 1)

    def test_admin_cannot_touch_other_college(self):
        beta_admin = self.client_for("admin@beta.test")
        for url, data in [
            (f"/admin/users/{self.a_teacher.id}/status", {"active": "0"}),
            (f"/admin/users/{self.a_teacher.id}/role", {"role": "college_admin"}),
            (f"/admin/users/{self.a_teacher.id}/verify", {}),
        ]:
            self.assertEqual(self.post(beta_admin, url, data).status_code, 404, url)
        db.session.refresh(self.a_teacher)
        self.assertTrue(self.a_teacher.active)
        self.assertEqual(self.a_teacher.role, "teacher")
        page = beta_admin.get("/admin/").data
        self.assertNotIn(b"teacher@alpha.test", page)
        self.assertNotIn(self.a.join_code.encode(), page)

    def test_admin_lists_only_own_college(self):
        page = self.client_for("admin@alpha.test").get("/admin/").data
        self.assertIn(b"teacher@alpha.test", page)
        self.assertNotIn(b"teacher@beta.test", page)

    def test_programmes_are_per_college(self):
        a_admin = self.client_for("admin@alpha.test")
        self.post(a_admin, "/admin/programmes", {"name": "B.Sc Nursing", "level": "UG"})
        self.assertEqual(self.client_for("teacher@alpha.test").get("/api/me").json["programmes"], ["B.Sc Nursing"])
        self.assertNotIn("B.Sc Nursing", self.client_for("teacher@beta.test").get("/api/me").json["programmes"])


class Roles(Base):
    def test_teacher_cannot_open_admin(self):
        t = self.client_for("teacher@alpha.test")
        self.assertEqual(t.get("/admin/").status_code, 403)
        self.assertEqual(self.post(t, "/admin/invite", {"email": "x@alpha.test"}).status_code, 403)
        self.assertEqual(self.post(t, f"/admin/users/{self.a_admin.id}/status", {"active": "0"}).status_code, 403)
        self.assertEqual(t.get("/platform-admin/").status_code, 403)

    def test_college_admin_cannot_open_platform_admin(self):
        self.assertEqual(self.client_for("admin@alpha.test").get("/platform-admin/").status_code, 403)

    def test_deactivated_user_signed_out(self):
        t = self.client_for("teacher@alpha.test")
        self.post(self.client_for("admin@alpha.test"), f"/admin/users/{self.a_teacher.id}/status", {"active": "0"})
        self.assertEqual(t.get("/api/me").status_code, 401)

    def test_last_admin_protected(self):
        admin = self.client_for("admin@alpha.test")
        self.post(admin, f"/admin/users/{self.a_admin.id}/status", {"active": "0"})
        db.session.refresh(self.a_admin)
        self.assertTrue(self.a_admin.active)

    def test_super_admin_creates_college(self):
        root = self.client_for("root@platform.test")
        r = self.post(root, "/platform-admin/colleges", {"name": "Gamma University", "admin_email": "dean@gamma.test"})
        self.assertEqual(r.status_code, 302)
        inst = Institution.query.filter_by(name="Gamma University").one()
        self.assertEqual(mailer.OUTBOX[-1]["to"], "dean@gamma.test")
        self.post(root, f"/platform-admin/colleges/{inst.id}/status", {"active": "0"})
        db.session.refresh(inst)
        self.assertEqual(inst.status, "suspended")


if __name__ == "__main__":
    unittest.main()
