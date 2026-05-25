"""
i18n_integration_demo.py
========================
Shows exactly how to wire i18n into app_enhanced.py.

Contains:
  • LanguageSelector  – a small combo that lives in the login window
  • AuthAndProjects   – full rewrite of the class using t() everywhere

Drop this file next to app_enhanced.py and import from it, or copy
the two classes back into app_enhanced.py directly.

Changes from the original:
  1.  `from i18n import t, i18n`  added at the top
  2.  Every user-visible string replaced with  t("key")
  3.  A LanguageSelector combo added to the header
  4.  i18n.on_lang_change(self._retranslate) registered so the UI
      rebuilds itself when the user switches language at runtime
"""

import sys
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTabWidget,
    QListWidget, QDialog, QComboBox, QMessageBox,
    QListWidgetItem,
)
from PySide6.QtCore import Qt

# ── i18n ──────────────────────────────────────────────────────────────
from i18n import t, i18n

# ── DB helpers (unchanged) ─────────────────────────────────────────────
from db_enhanced import (
    authenticate, register_user, check_account_locked,
    create_session, get_user_projects, create_project,
    update_user_profile,
)


# ======================================================================
# LANGUAGE SELECTOR
# ======================================================================

class LanguageSelector(QWidget):
    """
    Small combo box that lets the user pick the UI language.

    Add it to any layout:
        selector = LanguageSelector()
        layout.addWidget(selector)

    It automatically calls i18n.set_lang() and fires the registered
    on_lang_change callbacks when the selection changes.
    """

    LANG_LABELS = {
        "en": "🇬🇧 English",
        "ru": "🇷🇺 Русский",
    }

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        lbl = QLabel("🌐")
        lbl.setStyleSheet("color: #848D97; font-size: 14px;")
        layout.addWidget(lbl)

        self.combo = QComboBox()
        self.combo.setMinimumHeight(32)
        self.combo.setMinimumWidth(140)

        # Populate from available locale files
        for code in sorted(i18n.available_langs()):
            label = self.LANG_LABELS.get(code, code.upper())
            self.combo.addItem(label, code)

        # Set current selection to match active language
        idx = self.combo.findData(i18n.current_lang)
        if idx >= 0:
            self.combo.setCurrentIndex(idx)

        self.combo.currentIndexChanged.connect(self._on_change)
        layout.addWidget(self.combo)

    def _on_change(self, _index):
        code = self.combo.currentData()
        if code and code != i18n.current_lang:
            i18n.set_lang(code)


# ======================================================================
# AUTH + PROJECT SELECTOR  (i18n version)
# ======================================================================

class AuthAndProjects(QWidget):
    """
    Login / Register / Project selector window — fully translated.

    Key i18n patterns used here:

    1. Static labels at build time:
           QLabel(t("auth.username_label"))

    2. Window titles with placeholders:
           self.setWindowTitle(t("projects.window_title",
                                  username=self.username))

    3. QMessageBox strings:
           QMessageBox.warning(self, t("common.error"),
                               t("auth.fill_fields"))

    4. Runtime language switch:
           i18n.on_lang_change(self._retranslate)
           # _retranslate rebuilds the whole window
    """

    def __init__(self, on_project_open):
        super().__init__()
        self.on_project_open = on_project_open
        self.user_id = None
        self.username = None
        self.session_token = None

        self.setWindowTitle(t("app.title"))
        self.setFixedSize(550, 800)

        self._build_ui()

        # Re-build UI when language changes
        i18n.on_lang_change(self._retranslate)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        """Build (or rebuild) the entire widget layout."""
        # Clear existing layout if this is a retranslation
        old_layout = self.layout()
        if old_layout:
            # Qt doesn't have a simple "clear layout" — easiest workaround
            # is to reparent to a throwaway widget
            QWidget().setLayout(old_layout)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(30, 30, 30, 30)

        # ── Header ────────────────────────────────────────────────────
        header = QVBoxLayout()

        # Language selector (top-right style)
        lang_row = QHBoxLayout()
        lang_row.addStretch()
        lang_row.addWidget(LanguageSelector())
        header.addLayout(lang_row)

        title = QLabel(t("app.title"))
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)
        header.addWidget(title)

        subtitle = QLabel(t("app.subtitle"))
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #848D97; font-size: 13px; padding-bottom: 10px;")
        header.addWidget(subtitle)

        badge = QLabel(t("app.security_badge"))
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet("color: #238636; font-size: 11px; padding-bottom: 5px;")
        header.addWidget(badge)

        layout.addLayout(header)

        # ── Tabs ──────────────────────────────────────────────────────
        self.tabs = QTabWidget()
        self.tabs.addTab(self._login_tab(), t("auth.login_tab"))
        self.tabs.addTab(self._register_tab(), t("auth.register_tab"))
        layout.addWidget(self.tabs)

        # ── Project list (hidden until login) ─────────────────────────
        self.project_list = QListWidget()
        self.project_list.hide()
        self.project_list.itemDoubleClicked.connect(self.open_project)
        layout.addWidget(self.project_list)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_new = QPushButton(t("projects.create_button"))
        self.btn_new.setMinimumHeight(40)
        self.btn_new.clicked.connect(self.create_project)
        self.btn_new.hide()
        btn_row.addWidget(self.btn_new)

        self.btn_open = QPushButton(t("projects.open_button"))
        self.btn_open.setMinimumHeight(40)
        self.btn_open.clicked.connect(self.open_project_clicked)
        self.btn_open.hide()
        btn_row.addWidget(self.btn_open)

        layout.addLayout(btn_row)

        self.btn_profile = QPushButton(t("projects.profile_button"))
        self.btn_profile.setMinimumHeight(40)
        self.btn_profile.hide()
        layout.addWidget(self.btn_profile)

    def _login_tab(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setSpacing(15)
        l.setContentsMargins(20, 20, 20, 20)

        self.login_user = QLineEdit()
        self.login_user.setPlaceholderText(t("auth.username_placeholder"))
        self.login_user.setMinimumHeight(40)

        self.login_pass = QLineEdit()
        self.login_pass.setPlaceholderText(t("auth.password_placeholder"))
        self.login_pass.setEchoMode(QLineEdit.Password)
        self.login_pass.setMinimumHeight(40)
        self.login_pass.returnPressed.connect(self.login)

        self.login_warning = QLabel()
        self.login_warning.setStyleSheet("color: #F85149; font-size: 11px;")
        self.login_warning.setWordWrap(True)
        self.login_warning.hide()

        btn = QPushButton(t("auth.login_button"))
        btn.setMinimumHeight(45)
        btn.clicked.connect(self.login)

        forgot = QLabel(f'<a href="#" style="color: #58A6FF;">'
                        f'{t("auth.forgot_password")}</a>')
        forgot.setAlignment(Qt.AlignRight)
        forgot.linkActivated.connect(self.forgot_password)

        l.addWidget(QLabel(t("auth.username_label")))
        l.addWidget(self.login_user)
        l.addSpacing(10)
        l.addWidget(QLabel(t("auth.password_label")))
        l.addWidget(self.login_pass)
        l.addWidget(self.login_warning)
        l.addWidget(forgot)
        l.addSpacing(15)
        l.addWidget(btn)
        l.addStretch()
        return w

    def _register_tab(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setSpacing(15)
        l.setContentsMargins(20, 20, 20, 20)

        self.reg_user = QLineEdit()
        self.reg_user.setPlaceholderText(t("auth.username_placeholder"))
        self.reg_user.setMinimumHeight(40)

        self.reg_pass = QLineEdit()
        self.reg_pass.setPlaceholderText(t("auth.password_placeholder"))
        self.reg_pass.setEchoMode(QLineEdit.Password)
        self.reg_pass.setMinimumHeight(40)

        self.reg_pass_confirm = QLineEdit()
        self.reg_pass_confirm.setPlaceholderText(t("auth.confirm_password_placeholder"))
        self.reg_pass_confirm.setEchoMode(QLineEdit.Password)
        self.reg_pass_confirm.setMinimumHeight(40)

        self.reg_email = QLineEdit()
        self.reg_email.setPlaceholderText(t("auth.email_placeholder"))
        self.reg_email.setMinimumHeight(40)

        self.reg_fullname = QLineEdit()
        self.reg_fullname.setPlaceholderText(t("auth.fullname_placeholder"))
        self.reg_fullname.setMinimumHeight(40)

        req_label = QLabel(t("auth.password_requirements"))
        req_label.setStyleSheet("font-size: 10px; color: #848D97; padding: 10px;")
        req_label.setWordWrap(True)

        btn = QPushButton(t("auth.register_button"))
        btn.setMinimumHeight(45)
        btn.clicked.connect(self.register)

        l.addWidget(QLabel(t("auth.username_label")));  l.addWidget(self.reg_user)
        l.addSpacing(5)
        l.addWidget(QLabel(t("auth.password_label")));  l.addWidget(self.reg_pass)
        l.addSpacing(5)
        l.addWidget(QLabel(t("auth.confirm_password_label"))); l.addWidget(self.reg_pass_confirm)
        l.addWidget(req_label)
        l.addSpacing(5)
        l.addWidget(QLabel(t("auth.email_label")));     l.addWidget(self.reg_email)
        l.addSpacing(5)
        l.addWidget(QLabel(t("auth.fullname_label")));  l.addWidget(self.reg_fullname)
        l.addSpacing(15)
        l.addWidget(btn)
        l.addStretch()
        return w

    # ------------------------------------------------------------------
    # Runtime language switch
    # ------------------------------------------------------------------

    def _retranslate(self, _lang: str):
        """Called by i18n when the user changes language. Rebuilds UI."""
        self.setWindowTitle(t("app.title"))
        self._build_ui()

        # If user is already logged in, stay on the projects view
        if self.user_id is not None:
            self.enter_projects()

    # ------------------------------------------------------------------
    # Login / Register logic  (unchanged, only strings swapped)
    # ------------------------------------------------------------------

    def login(self):
        username = self.login_user.text().strip()
        password = self.login_pass.text().strip()

        if not username or not password:
            QMessageBox.warning(self, t("common.error"), t("auth.fill_fields"))
            return

        locked, message = check_account_locked(username)
        if locked:
            self.login_warning.setText(f"⚠️ {message}")
            self.login_warning.show()
            return
        else:
            self.login_warning.hide()

        user = authenticate(username, password)
        if not user:
            QMessageBox.warning(self, t("auth.login_failed_title"),
                                t("auth.login_failed_msg"))
            return

        self.user_id = user[0]
        self.username = user[1]
        self.session_token = create_session(self.user_id)
        self.enter_projects()

    def register(self):
        username  = self.reg_user.text().strip()
        password  = self.reg_pass.text().strip()
        confirm   = self.reg_pass_confirm.text().strip()
        email     = self.reg_email.text().strip()
        fullname  = self.reg_fullname.text().strip()

        if not username or not password:
            QMessageBox.warning(self, t("common.error"), t("auth.fields_required"))
            return

        if password != confirm:
            QMessageBox.warning(self, t("common.error"), t("auth.passwords_no_match"))
            return

        success, errors = register_user(username, password, email)
        if not success:
            QMessageBox.warning(self, t("common.error"),
                                "\n".join(errors) if errors else "Registration failed")
            return

        if fullname:
            user = authenticate(username, password)
            if user:
                update_user_profile(user[0], full_name=fullname)

        QMessageBox.information(self, t("auth.register_success_title"),
                                t("auth.register_success_msg"))

        self.tabs.setCurrentIndex(0)
        self.login_user.setText(username)
        self.login_pass.setFocus()

    def forgot_password(self):
        QMessageBox.information(self, t("auth.forgot_title"),
                                t("auth.forgot_msg"))

    def enter_projects(self):
        self.tabs.hide()
        self.project_list.show()
        self.btn_new.show()
        self.btn_open.show()
        self.btn_profile.show()
        self.setWindowTitle(
            t("projects.window_title", username=self.username)
        )
        self.reload_projects()

    def reload_projects(self):
        self.project_list.clear()
        projects = get_user_projects(self.user_id)

        if not projects:
            item = QListWidgetItem(t("projects.no_projects"))
            item.setFlags(Qt.ItemIsEnabled)
            self.project_list.addItem(item)
            return

        for pid, name, desc, role, status, created in projects:
            status_icon = "📦" if status == "active" else "📁"
            role_icon = {"owner": "👑", "editor": "✏️", "viewer": "👁️"}.get(role, "👤")
            desc_text = f"\n{desc[:60]}..." if desc else ""
            item = QListWidgetItem(f"{status_icon} {name} {role_icon}{desc_text}")
            item.setData(Qt.UserRole, pid)
            self.project_list.addItem(item)

    def create_project(self):
        # Use the existing CreateProjectDialog — it would be translated
        # the same way; omitted here to keep this demo focused
        from PySide6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(
            self, t("projects.create_title"), t("projects.create_name_label")
        )
        if ok and name.strip():
            create_project(self.user_id, name.strip(), "")
            self.reload_projects()

    def open_project_clicked(self):
        item = self.project_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            QMessageBox.warning(self, t("projects.no_selection"),
                                t("projects.no_selection_msg"))
            return
        self.open_project(item)

    def open_project(self, item=None):
        if item is None:
            item = self.project_list.currentItem()
        if item and item.data(Qt.UserRole):
            self.on_project_open(
                self.user_id, self.username,
                item.data(Qt.UserRole), self.session_token
            )
            self.close()


# ======================================================================
# QUICK DEMO  –  python i18n_integration_demo.py
# ======================================================================
if __name__ == "__main__":
    from db_enhanced import init_db
    init_db()

    app = QApplication(sys.argv)
    app.setStyleSheet(open("styles.qss", encoding="utf-8").read())

    def open_project(uid, uname, pid, token):
        QMessageBox.information(None, "Opened",
                                f"Project {pid} opened by {uname}")

    win = AuthAndProjects(open_project)
    win.show()
    sys.exit(app.exec())
