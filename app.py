import sys
import os
import json
import re
from datetime import datetime
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QTabWidget, QStackedWidget,
    QListWidget, QDialog, QTextEdit, QComboBox, QInputDialog, QMessageBox,
    QScrollArea, QFrame, QListWidgetItem, QCheckBox, QSpinBox, QDialogButtonBox,
    QFileDialog, QProgressBar, QRadioButton, QButtonGroup, QDateEdit, QSplitter,
    QToolButton, QMenu, QSizePolicy
)
from PySide6.QtCore import Qt, QTimer, Signal, QDate, QSize, QThread
from PySide6.QtGui import QFont, QPalette, QColor, QIcon, QPixmap, QAction
from typing import Callable, Optional
from db import *
from i18n import t, i18n

try:
    from icons import (
        icon  as _icon, px as _px,
        priority_icon as _prio_icon,
        result_icon   as _res_icon,
        C_BLUE, C_GREEN, C_RED, C_ORANGE, C_MUTED, C_DEFAULT,
    )
except ImportError:
    def _icon(*a, **kw):      return QIcon()
    def _px(*a, **kw):        return QPixmap()
    def _prio_icon(*a, **kw): return QIcon()
    def _res_icon(*a, **kw):  return QIcon()
    C_BLUE=C_GREEN=C_RED=C_ORANGE=C_MUTED=C_DEFAULT="#E6EDF3"


# ----------------------- ASSET HELPER -----------------------
import os as _os, sys as _sys

def _asset(name):
    """Resolve path to bundled or dev asset."""
    if getattr(_sys, 'frozen', False):
        base = _sys._MEIPASS
    else:
        base = _os.path.dirname(_os.path.abspath(__file__))
    return _os.path.join(base, name)


def _make_icon(path):
    if _os.path.exists(path):
        return QIcon(path)
    return QIcon()


# ----------------------- STYLES -----------------------
def load_styles(app):
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS  # bundled resources live here in PyInstaller 6+
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    qss_path = os.path.join(base, "styles.qss")
    if os.path.exists(qss_path):
        try:
            with open(qss_path, 'r', encoding='utf-8') as f:
                app.setStyleSheet(f.read())
        except Exception as e:
            print(f"Stylesheet error: {e}")


# ----------------------- LANGUAGE SELECTOR -----------------------
class LanguageSelector(QWidget):
    LANG_LABELS = {
        "en": "English",
        "ru": "Русский",
    }

    def __init__(self, parent=None, on_change=None):
        super().__init__(parent)
        self.on_change_cb = on_change

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        lbl = QLabel()
        lbl.setPixmap(_px("globe", C_MUTED, 16))
        layout.addWidget(lbl)

        self.combo = QComboBox()
        self.combo.setMinimumHeight(32)
        self.combo.setMinimumWidth(140)

        for code in sorted(i18n.available_langs()):
            label = self.LANG_LABELS.get(code, code.upper())
            self.combo.addItem(label, code)

        idx = self.combo.findData(i18n.current_lang)
        if idx >= 0:
            self.combo.setCurrentIndex(idx)

        self.combo.currentIndexChanged.connect(self._on_change)
        layout.addWidget(self.combo)

    def _on_change(self, _index):
        code = self.combo.currentData()
        if code and code != i18n.current_lang:
            i18n.set_lang(code)
            if self.on_change_cb:
                self.on_change_cb(code)

# ----------------------- BACKGROUND LOADER -----------------------
class DataLoaderThread(QThread):
    """Runs any callable in a background thread."""
    result = Signal(object)
    error  = Signal(str)

    def __init__(self, func, *args, **kwargs):
        super().__init__()
        self._func   = func
        self._args   = args
        self._kwargs = kwargs

    def run(self):
        try:
            self.result.emit(self._func(*self._args, **self._kwargs))
        except Exception as e:
            self.error.emit(str(e))


# ----------------------- PASSWORD STRENGTH INDICATOR -----------------------
class PasswordStrengthIndicator(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 5, 0, 5)

        self.label = QLabel(t("password_strength.label_prefix"))
        self.label.setStyleSheet("font-size: 11px; color: #848D97;")
        layout.addWidget(self.label)

        self.strength_bar = QProgressBar()
        self.strength_bar.setRange(0, 5)
        self.strength_bar.setValue(0)
        self.strength_bar.setTextVisible(False)
        self.strength_bar.setMaximumHeight(8)
        layout.addWidget(self.strength_bar)

        self.errors_label = QLabel()
        self.errors_label.setStyleSheet("font-size: 10px; color: #F85149;")
        self.errors_label.setWordWrap(True)
        layout.addWidget(self.errors_label)

    def update_strength(self, password):
        errors = validate_password(password)
        if not password:
            self.strength_bar.setValue(0)
            self.label.setText(t("password_strength.label_prefix"))
            self.errors_label.clear()
            return

        strength = 5 - len(errors)
        self.strength_bar.setValue(strength)

        if strength == 5:
            color = "#238636"
            text = t("password_strength.strong")
        elif strength >= 3:
            color = "#FFA657"
            text = t("password_strength.medium")
        else:
            color = "#F85149"
            text = t("password_strength.weak")

        self.strength_bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid #30363D; border-radius: 4px;
                background-color: #0D1117;
            }}
            QProgressBar::chunk {{
                background-color: {color}; border-radius: 3px;
            }}
        """)
        self.label.setText(
            f"{t('password_strength.label_prefix')}"
            f"<span style='color:{color};'>{text}</span>"
        )
        self.label.setTextFormat(Qt.RichText)

        if errors:
            self.errors_label.setText("\n".join(errors))
            self.errors_label.setStyleSheet("font-size: 10px; color: #F85149;")
        else:
            self.errors_label.setText(t("password_strength.all_ok"))
            self.errors_label.setStyleSheet("font-size: 10px; color: #238636;")


# ----------------------- AUTH + PROJECT SELECTOR -----------------------
class AuthAndProjects(QWidget):
    def __init__(self, on_project_open):
        super().__init__()
        self.on_project_open = on_project_open
        self.user_id = None
        self.username = None
        self.session_token = None

        self.setWindowTitle(t("app.title"))
        self.setFixedSize(550, 750)

        self._build_ui()
        i18n.on_lang_change(self._retranslate)

    def _build_ui(self):
        old = self.layout()
        if old:
            QWidget().setLayout(old)

        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)

        # ── Top bar: logo + language selector ─────────────────────────
        top_bar = QFrame()
        top_bar.setStyleSheet("background-color: #161B22; border-bottom: 1px solid #30363D;")
        top_bar.setFixedHeight(60)
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(20, 0, 20, 0)

        logo_path = _asset("logo_icon.png")
        if _os.path.exists(logo_path):
            logo_lbl = QLabel()
            logo_lbl.setStyleSheet("background: transparent; border: none;")
            logo_lbl.setPixmap(
                QPixmap(logo_path).scaledToHeight(36, Qt.SmoothTransformation))
            top_layout.addWidget(logo_lbl)
            top_layout.addSpacing(10)

        app_name = QLabel(t("app.title"))
        app_name.setStyleSheet("font-size: 14pt; font-weight: bold; color: #58A6FF;")
        top_layout.addWidget(app_name)
        top_layout.addStretch()
        top_layout.addWidget(LanguageSelector(self, self.on_language_changed))
        layout.addWidget(top_bar)

        # ── Centre card ───────────────────────────────────────────────
        centre = QWidget()
        centre.setStyleSheet("background-color: #0D1117;")
        centre_layout = QVBoxLayout(centre)
        centre_layout.setContentsMargins(40, 30, 40, 30)
        centre_layout.setSpacing(20)

        # Security badge
        badge = QLabel(t("app.security_badge"))
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet("color: #238636; font-size: 10px;")
        centre_layout.addWidget(badge)

        # Auth tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabBar::tab { padding: 10px 30px; font-size: 11pt; }
        """)
        self.tabs.addTab(self.login_tab(), t("auth.login_tab"))
        self.tabs.addTab(self.register_tab(), t("auth.register_tab"))
        centre_layout.addWidget(self.tabs)

        # Project list (hidden until login)
        self.project_list = QListWidget()
        self.project_list.setSpacing(3)
        self.project_list.setStyleSheet("""
            QListWidget::item {
                border: 1px solid #21262D;
                border-radius: 6px;
                padding: 10px 14px;
                margin: 2px 0;
            }
            QListWidget::item:selected {
                border-color: #58A6FF;
                background-color: #1C2D4A;
            }
            QListWidget::item:hover:!selected {
                border-color: #30363D;
                background-color: #161B22;
            }
        """)
        self.project_list.hide()
        self.project_list.itemDoubleClicked.connect(self.open_project)
        centre_layout.addWidget(self.project_list)

        # Project action buttons
        proj_btn_row = QHBoxLayout()
        proj_btn_row.setSpacing(10)

        self.btn_new = QPushButton(t("projects.create_button"))
        self.btn_new.setMinimumHeight(40)
        self.btn_new.setStyleSheet(
            "background-color: #238636; color: white; border-color: #2EA043;")
        self.btn_new.clicked.connect(self.create_project)
        self.btn_new.hide()
        proj_btn_row.addWidget(self.btn_new)

        self.btn_open = QPushButton(t("projects.open_button"))
        self.btn_open.setMinimumHeight(40)
        self.btn_open.clicked.connect(self.open_project_clicked)
        self.btn_open.hide()
        proj_btn_row.addWidget(self.btn_open)

        self.btn_profile = QPushButton(t("projects.profile_button"))
        self.btn_profile.setMinimumHeight(40)
        self.btn_profile.clicked.connect(self.open_profile)
        self.btn_profile.hide()
        proj_btn_row.addWidget(self.btn_profile)

        centre_layout.addLayout(proj_btn_row)
        layout.addWidget(centre)
    def on_language_changed(self, code):
        self._retranslate(code)

    def _retranslate(self, _lang):
        self.setWindowTitle(t("app.title"))

        # update buttons
        self.btn_new.setText(t("projects.create_button"))
        self.btn_open.setText(t("projects.open_button"))
        self.btn_profile.setText(t("projects.profile_button"))

        # update tabs
        self.tabs.setTabText(0, t("auth.login_tab"))
        self.tabs.setTabText(1, t("auth.register_tab"))
        # reload visible data ONLY
        if self.user_id:
            self.reload_projects()


    def login_tab(self):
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

        forgot_link = QLabel(
            f'<a href="#" style="color: #58A6FF;">{t("auth.forgot_password")}</a>'
        )
        forgot_link.setAlignment(Qt.AlignRight)
        forgot_link.linkActivated.connect(self.forgot_password)

        l.addWidget(QLabel(t("auth.username_label")))
        l.addWidget(self.login_user)
        l.addSpacing(10)
        l.addWidget(QLabel(t("auth.password_label")))
        l.addWidget(self.login_pass)
        l.addWidget(self.login_warning)
        l.addWidget(forgot_link)
        l.addSpacing(15)
        l.addWidget(btn)
        l.addStretch()
        return w

    def register_tab(self):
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
        self.reg_pass.textChanged.connect(self.update_password_strength)

        self.password_strength = PasswordStrengthIndicator()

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

        requirements_label = QLabel(t("auth.password_requirements"))
        requirements_label.setStyleSheet("font-size: 10px; color: #848D97; padding: 10px;")
        requirements_label.setWordWrap(True)

        btn = QPushButton(t("auth.register_button"))
        btn.setMinimumHeight(45)
        btn.clicked.connect(self.register)

        l.addWidget(QLabel(t("auth.username_label")))
        l.addWidget(self.reg_user)
        l.addSpacing(5)
        l.addWidget(QLabel(t("auth.password_label")))
        l.addWidget(self.reg_pass)
        l.addWidget(self.password_strength)
        l.addSpacing(5)
        l.addWidget(QLabel(t("auth.confirm_password_label")))
        l.addWidget(self.reg_pass_confirm)
        l.addWidget(requirements_label)
        l.addSpacing(5)
        l.addWidget(QLabel(t("auth.email_label")))
        l.addWidget(self.reg_email)
        l.addSpacing(5)
        l.addWidget(QLabel(t("auth.fullname_label")))
        l.addWidget(self.reg_fullname)
        l.addSpacing(15)
        l.addWidget(btn)
        l.addStretch()
        return w

    def update_password_strength(self, password):
        self.password_strength.update_strength(password)

    def login(self):
        username = self.login_user.text().strip()
        password = self.login_pass.text().strip()

        if not username or not password:
            QMessageBox.warning(self, t("common.error"), t("auth.fill_fields"))
            return

        locked, message = check_account_locked(username)
        if locked:
            self.login_warning.setText(message)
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
        username = self.reg_user.text().strip()
        password = self.reg_pass.text().strip()
        password_confirm = self.reg_pass_confirm.text().strip()
        email = self.reg_email.text().strip()
        fullname = self.reg_fullname.text().strip()

        if not username or not password:
            QMessageBox.warning(self, t("common.error"), t("auth.fields_required"))
            return

        if password != password_confirm:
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
        QMessageBox.information(self, t("auth.forgot_title"), t("auth.forgot_msg"))

    def enter_projects(self):
        self.tabs.hide()
        self.project_list.show()
        self.btn_new.show()
        self.btn_open.show()
        self.btn_profile.show()
        self.setWindowTitle(t("projects.window_title", username=self.username))
        self.reload_projects()

    def reload_projects(self):
        self.project_list.clear()
        projects = get_user_projects(self.user_id)

        if not projects:
            item = QListWidgetItem(t("projects.no_projects"))
            item.setFlags(Qt.ItemIsEnabled)
            self.project_list.addItem(item)
            return

        role_labels = {"owner": "Owner", "editor": "Editor", "viewer": "Viewer"}

        for pid, name, desc, role, status, created in projects:
            role_badge = role_labels.get(role, role)
            desc_line  = f"  -  {desc[:55]}..." if desc and len(desc) > 55 else (f"  -  {desc}" if desc else "")
            text = f"{name}    [{role_badge}]{desc_line}"
            item = QListWidgetItem(text)
            item.setIcon(_icon("folder-open" if status == "active" else "archive",
                               C_GREEN if status == "active" else C_MUTED, 16))
            item.setData(Qt.UserRole, pid)
            self.project_list.addItem(item)

    def create_project(self):
        dlg = CreateProjectDialog(self)
        if dlg.exec() == QDialog.Accepted:
            name, desc = dlg.get_values()
            if name:
                create_project(self.user_id, name, desc)
                self.reload_projects()

    def open_project_clicked(self):
        item = self.project_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            QMessageBox.warning(self, t("projects.no_selection"),
                                t("projects.no_selection_msg"))
            return
        self.open_project(item)

    def open_project(self, item=None):
        if item and item.data(Qt.UserRole):
            self.current_project_id = item.data(Qt.UserRole)  # ✅ ADD THIS
            self.on_project_open(
                self.user_id,
                self.username,
                self.current_project_id,
                self.session_token
            )

    def open_profile(self):
        EnhancedProfileDialog(self.user_id, self).exec()


# ----------------------- CREATE PROJECT DIALOG -----------------------
class CreateProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setWindowTitle(t("projects.create_title"))
        self.setFixedSize(500, 350)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        title_label = QLabel(t("projects.create_title"))
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #58A6FF;")
        layout.addWidget(title_label)

        layout.addWidget(QLabel(t("projects.create_name_label")))
        self.name = QLineEdit()
        self.name.setPlaceholderText(t("projects.create_name_placeholder"))
        self.name.setMinimumHeight(40)
        self.name.setMinimumWidth(450)
        layout.addWidget(self.name)

        layout.addWidget(QLabel(t("projects.create_desc_label")))
        self.desc = QTextEdit()
        self.desc.setPlaceholderText(t("projects.create_desc_placeholder"))
        self.desc.setMinimumHeight(100)
        self.desc.setMaximumHeight(150)
        self.desc.setMinimumWidth(450)
        layout.addWidget(self.desc)

        btn_layout = QHBoxLayout()
        back_btn = QPushButton(t("nav.back"))
        back_btn.setMinimumHeight(35)
        back_btn.clicked.connect(self.reject)
        btn_layout.addWidget(back_btn)
        btn_layout.addStretch()
        cancel_btn = QPushButton(t("projects.cancel"))
        cancel_btn.setMinimumHeight(35)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        create_btn = QPushButton(t("projects.create_button_confirm"))
        create_btn.setMinimumHeight(35)
        create_btn.setStyleSheet("background-color: #238636; color: white; border-color: #2EA043;")
        create_btn.clicked.connect(self.validate_and_accept)
        btn_layout.addWidget(create_btn)
        layout.addLayout(btn_layout)

    def validate_and_accept(self):
        if not self.name.text().strip():
            QMessageBox.warning(self, t("common.error"), t("projects.name_required"))
            return
        self.accept()

    def get_values(self):
        return self.name.text().strip(), self.desc.toPlainText().strip()


# ----------------------- ENHANCED PROFILE DIALOG -----------------------
class EnhancedProfileDialog(QDialog):
    def __init__(self, user_id, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.user_id = user_id
        self.setWindowTitle(t("profile.title"))
        self.setFixedSize(500, 600)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        title_label = QLabel(t("profile.title"))
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #58A6FF;")
        layout.addWidget(title_label)

        user = get_user_by_id(user_id)
        if user:
            layout.addWidget(QLabel(f"<b>{t('profile.username_label')}</b> {user[1]}"))
            if user[7]:
                lbl = QLabel(f"<b>{t('profile.last_login_label')}</b> {str(user[7])[:19]}")
                lbl.setStyleSheet("color: #848D97; font-size: 11px;")
                layout.addWidget(lbl)

            tabs = QTabWidget()
            tabs.addTab(self.create_profile_tab(user), t("profile.tab_profile"))
            tabs.addTab(self.create_security_tab(), t("profile.tab_security"))
            tabs.addTab(self.create_preferences_tab(user), t("profile.tab_preferences"))
            layout.addWidget(tabs)

            btn_row = QHBoxLayout()
            back_btn = QPushButton(t("nav.back"))
            back_btn.setMinimumHeight(40)
            back_btn.clicked.connect(self.reject)
            btn_row.addWidget(back_btn)
            btn_row.addStretch()
            save_btn = QPushButton(t("profile.save_button"))
            save_btn.setMinimumHeight(40)
            save_btn.setStyleSheet("background-color: #238636; color: white; border-color: #2EA043;")
            save_btn.clicked.connect(self.save)
            btn_row.addWidget(save_btn)
            layout.addLayout(btn_row)

        layout.addStretch()

    def create_profile_tab(self, user):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setSpacing(10)
        l.setContentsMargins(10, 10, 10, 10)
        l.addWidget(QLabel(t("profile.email_label")))
        self.email = QLineEdit(user[2] or "")
        self.email.setPlaceholderText(t("profile.email_placeholder"))
        self.email.setMinimumHeight(35)
        l.addWidget(self.email)
        l.addWidget(QLabel(t("profile.fullname_label")))
        self.fullname = QLineEdit(user[3] or "")
        self.fullname.setPlaceholderText(t("profile.fullname_placeholder"))
        self.fullname.setMinimumHeight(35)
        l.addWidget(self.fullname)
        l.addStretch()
        return w

    def create_security_tab(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setSpacing(15)
        l.setContentsMargins(10, 10, 10, 10)

        security_frame = QFrame()
        security_frame.setFrameShape(QFrame.StyledPanel)
        sl = QVBoxLayout(security_frame)
        sl.addWidget(QLabel(f"<b>{t('profile.change_password_title')}</b>"))
        change_pass_btn = QPushButton(t("profile.change_password_button"))
        change_pass_btn.setMinimumHeight(35)
        change_pass_btn.clicked.connect(self.change_password)
        sl.addWidget(change_pass_btn)
        l.addWidget(security_frame)

        sessions_frame = QFrame()
        sessions_frame.setFrameShape(QFrame.StyledPanel)
        ssl = QVBoxLayout(sessions_frame)
        ssl.addWidget(QLabel(f"<b>{t('profile.sessions_title')}</b>"))
        logout_all_btn = QPushButton(t("profile.logout_all_button"))
        logout_all_btn.setMinimumHeight(35)
        logout_all_btn.clicked.connect(self.logout_all_devices)
        ssl.addWidget(logout_all_btn)
        info = QLabel(t("profile.logout_all_info"))
        info.setStyleSheet("color: #848D97; font-size: 11px;")
        info.setWordWrap(True)
        ssl.addWidget(info)
        l.addWidget(sessions_frame)
        l.addStretch()
        return w

    def create_preferences_tab(self, user):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setSpacing(10)
        l.setContentsMargins(10, 10, 10, 10)
        l.addWidget(QLabel(t("profile.timezone_label")))
        self.timezone = QComboBox()
        self.timezone.addItems(['UTC', 'America/New_York', 'America/Los_Angeles',
                                'Europe/London', 'Europe/Paris', 'Asia/Tokyo'])
        self.timezone.setCurrentText(user[4] or 'UTC')
        self.timezone.setMinimumHeight(35)
        l.addWidget(self.timezone)
        l.addWidget(QLabel(t("profile.theme_label")))
        self.theme = QComboBox()
        self.theme.addItems(['dark', 'light'])
        self.theme.setCurrentText(user[5] or 'dark')
        self.theme.setMinimumHeight(35)
        l.addWidget(self.theme)
        self.notifications = QCheckBox(t("profile.notifications_label"))
        self.notifications.setChecked(bool(user[6]))
        l.addWidget(self.notifications)
        l.addStretch()
        return w

    def change_password(self):
        dlg = ChangePasswordDialog(self.user_id, self)
        if dlg.exec() == QDialog.Accepted:
            QMessageBox.information(self, t("common.success"), t("profile.change_pass_success"))

    def logout_all_devices(self):
        reply = QMessageBox.question(self, t("profile.logout_confirm_title"),
                                     t("profile.logout_confirm_msg"),
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            logout_all_sessions(self.user_id)
            QMessageBox.information(self, t("common.success"), t("profile.logout_success"))

    def save(self):
        update_user_profile(
            self.user_id,
            email=self.email.text().strip() or None,
            full_name=self.fullname.text().strip() or None,
            timezone=self.timezone.currentText(),
            theme=self.theme.currentText(),
            notifications_enabled=self.notifications.isChecked()
        )
        QMessageBox.information(self, t("common.success"), t("profile.save_success"))
        self.accept()


# ----------------------- CHANGE PASSWORD DIALOG -----------------------
class ChangePasswordDialog(QDialog):
    def __init__(self, user_id, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.user_id = user_id
        self.setWindowTitle(t("change_password.title"))
        self.setFixedSize(450, 450)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel(t("change_password.title"))
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #58A6FF;")
        layout.addWidget(title)

        layout.addWidget(QLabel(t("change_password.current_label")))
        self.current_password = QLineEdit()
        self.current_password.setEchoMode(QLineEdit.Password)
        self.current_password.setMinimumHeight(40)
        layout.addWidget(self.current_password)

        layout.addSpacing(10)
        layout.addWidget(QLabel(t("change_password.new_label")))
        self.new_password = QLineEdit()
        self.new_password.setEchoMode(QLineEdit.Password)
        self.new_password.setMinimumHeight(40)
        self.new_password.textChanged.connect(self.update_password_strength)
        layout.addWidget(self.new_password)

        self.password_strength = PasswordStrengthIndicator()
        layout.addWidget(self.password_strength)

        layout.addWidget(QLabel(t("change_password.confirm_label")))
        self.confirm_password = QLineEdit()
        self.confirm_password.setEchoMode(QLineEdit.Password)
        self.confirm_password.setMinimumHeight(40)
        layout.addWidget(self.confirm_password)

        layout.addStretch()

        btn_layout = QHBoxLayout()
        back_btn = QPushButton(t("nav.back"))
        back_btn.setMinimumHeight(35)
        back_btn.clicked.connect(self.reject)
        btn_layout.addWidget(back_btn)
        btn_layout.addStretch()
        cancel_btn = QPushButton(t("common.cancel"))
        cancel_btn.setMinimumHeight(35)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        change_btn = QPushButton(t("change_password.button"))
        change_btn.setMinimumHeight(35)
        change_btn.setStyleSheet("background-color: #238636; color: white; border-color: #2EA043;")
        change_btn.clicked.connect(self.change_password)
        btn_layout.addWidget(change_btn)
        layout.addLayout(btn_layout)

    def update_password_strength(self, password):
        self.password_strength.update_strength(password)

    def change_password(self):
        current = self.current_password.text()
        new_pass = self.new_password.text()
        confirm = self.confirm_password.text()

        if not current or not new_pass:
            QMessageBox.warning(self, t("common.error"), t("change_password.fill_all"))
            return
        if new_pass != confirm:
            QMessageBox.warning(self, t("common.error"), t("change_password.no_match"))
            return

        success, message = change_password(self.user_id, current, new_pass)
        if success:
            self.accept()
        else:
            QMessageBox.warning(self, t("common.error"), message)


# ----------------------- TEST CASE DIALOG -----------------------
class TestCaseDialog(QDialog):
    def __init__(self, project_id, user_id, test_id=None, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.project_id = project_id
        self.user_id = user_id
        self.test_id = test_id

        self.setWindowTitle(t("test_case.edit_title") if test_id else t("test_case.add_title"))
        self.setMinimumSize(650, 650)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 20, 20, 20)

        title_label = QLabel(t("test_case.edit_title") if test_id else t("test_case.add_title"))
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #58A6FF;")
        layout.addWidget(title_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setSpacing(10)

        scroll_layout.addWidget(QLabel(t("test_case.title_label")))
        self.title = QLineEdit()
        self.title.setPlaceholderText(t("test_case.title_placeholder"))
        self.title.setMinimumHeight(40)
        self.title.setMinimumWidth(550)
        scroll_layout.addWidget(self.title)

        scroll_layout.addWidget(QLabel(t("test_case.desc_label")))
        self.description = QTextEdit()
        self.description.setPlaceholderText(t("test_case.desc_placeholder"))
        self.description.setMaximumHeight(80)
        scroll_layout.addWidget(self.description)

        scroll_layout.addWidget(QLabel(t("test_case.steps_label")))
        self.steps = QTextEdit()
        self.steps.setPlaceholderText(t("test_case.steps_placeholder"))
        scroll_layout.addWidget(self.steps)

        scroll_layout.addWidget(QLabel(t("test_case.expected_label")))
        self.expected = QTextEdit()
        self.expected.setPlaceholderText(t("test_case.expected_placeholder"))
        scroll_layout.addWidget(self.expected)

        options_layout = QHBoxLayout()
        priority_layout = QVBoxLayout()
        priority_layout.addWidget(QLabel(t("test_case.priority_label")))
        self.priority = QComboBox()
        self.priority.addItems(["low", "medium", "high", "critical"])
        self.priority.setCurrentText("medium")
        self.priority.setMinimumHeight(35)
        priority_layout.addWidget(self.priority)
        options_layout.addLayout(priority_layout)

        if test_id:
            status_layout = QVBoxLayout()
            status_layout.addWidget(QLabel(t("test_case.status_label")))
            self.status = QComboBox()
            self.status.addItems(["draft", "active", "deprecated"])
            self.status.setMinimumHeight(35)
            status_layout.addWidget(self.status)
            options_layout.addLayout(status_layout)

        scroll_layout.addLayout(options_layout)

        scroll_layout.addWidget(QLabel(t("test_case.tags_label")))
        self.tags = QLineEdit()
        self.tags.setPlaceholderText(t("test_case.tags_placeholder"))
        self.tags.setMinimumHeight(40)
        self.tags.setMinimumWidth(550)
        scroll_layout.addWidget(self.tags)

        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        btn_layout = QHBoxLayout()
        back_btn = QPushButton(t("nav.back"))
        back_btn.setMinimumHeight(35)
        back_btn.clicked.connect(self.reject)
        btn_layout.addWidget(back_btn)
        btn_layout.addStretch()
        cancel_btn = QPushButton(t("common.cancel"))
        cancel_btn.setMinimumHeight(35)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        save_btn = QPushButton(t("test_case.save_button"))
        save_btn.setMinimumHeight(35)
        save_btn.setStyleSheet("background-color: #238636; color: white; border-color: #2EA043;")
        save_btn.clicked.connect(self.save)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

        if test_id:
            self.load_test_case()

    def load_test_case(self):
        tc = get_test_case_details(self.test_id)
        if tc:
            self.title.setText(tc[2] or "")
            self.description.setText(tc[3] or "")
            self.steps.setText(tc[4] or "")
            self.expected.setText(tc[5] or "")
            self.priority.setCurrentText(tc[6] or "medium")
            if hasattr(self, 'status'):
                self.status.setCurrentText(tc[7] or "draft")
            self.tags.setText(tc[10] or "")

    def save(self):
        if not self.title.text().strip():
            QMessageBox.warning(self, t("common.error"), t("test_case.title_required"))
            return

        if self.test_id:
            update_test_case(
                self.test_id,
                self.title.text().strip(),
                self.description.toPlainText().strip(),
                self.steps.toPlainText().strip(),
                self.expected.toPlainText().strip(),
                self.priority.currentText(),
                self.status.currentText(),
                self.tags.text().strip()
            )
        else:
            create_test_case(
                self.project_id,
                self.title.text().strip(),
                self.description.toPlainText().strip(),
                self.steps.toPlainText().strip(),
                self.expected.toPlainText().strip(),
                self.priority.currentText(),
                self.tags.text().strip(),
                self.user_id
            )
        self.accept()


# ----------------------- TEST CASE DETAILS DIALOG -----------------------
class TestCaseDetailsDialog(QDialog):
    def __init__(self, test_id, user_id, role, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.test_id = test_id
        self.user_id = user_id
        self.role = role
        self._loader = None

        self.setWindowTitle(t("test_case.tab_details"))
        self.resize(750, 650)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        tabs = QTabWidget()
        tabs.addTab(self.details_tab(), t("test_case.tab_details"))
        tabs.addTab(self.executions_tab(), t("test_case.tab_executions"))
        tabs.addTab(self.comments_tab(), t("test_case.tab_comments"))
        tabs.addTab(self.attachments_tab(), t("test_case.tab_attachments"))
        layout.addWidget(tabs)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        back_btn = QPushButton(t("nav.back"))
        back_btn.setMinimumHeight(40)
        back_btn.clicked.connect(self.accept)
        btn_layout.addWidget(back_btn)

        if role in ("owner", "editor"):
            edit_btn = QPushButton(t("test_case.edit_button"))
            edit_btn.setMinimumHeight(40)
            edit_btn.clicked.connect(self.edit_test)
            btn_layout.addWidget(edit_btn)

            duplicate_btn = QPushButton(t("test_case.duplicate_button"))
            duplicate_btn.setMinimumHeight(40)
            duplicate_btn.clicked.connect(self.duplicate_test)
            btn_layout.addWidget(duplicate_btn)

        execute_btn = QPushButton(t("test_case.run_button"))
        execute_btn.setMinimumHeight(40)
        execute_btn.clicked.connect(self.execute_test)
        btn_layout.addWidget(execute_btn)

        export_btn = QPushButton(t("test_case.export_button"))
        export_btn.setMinimumHeight(40)
        export_btn.clicked.connect(self.export_test)
        btn_layout.addWidget(export_btn)

        layout.addLayout(btn_layout)
        self._start_loading()

    def details_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(10, 10, 10, 10)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        self.details_layout = QVBoxLayout(content)
        self.details_layout.setSpacing(10)
        scroll.setWidget(content)
        layout.addWidget(scroll)
        return w

    def executions_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(10, 10, 10, 10)
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel(t("activity.filter_label")))
        self.exec_filter = QComboBox()
        self.exec_filter.addItems([t("common.all"), "passed", "failed", "blocked", "skipped"])
        self.exec_filter.setMinimumHeight(35)
        self.exec_filter.currentTextChanged.connect(self.filter_executions)
        filter_layout.addWidget(self.exec_filter)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)
        self.exec_list = QListWidget()
        self.exec_list.setSpacing(5)
        layout.addWidget(self.exec_list)
        return w

    def comments_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(10, 10, 10, 10)
        self.comment_list = QListWidget()
        self.comment_list.setSpacing(5)
        layout.addWidget(self.comment_list)
        add_layout = QHBoxLayout()
        self.comment_input = QLineEdit()
        self.comment_input.setPlaceholderText(t("test_case.comment_placeholder"))
        self.comment_input.setMinimumHeight(35)
        self.comment_input.returnPressed.connect(self.add_comment)
        add_layout.addWidget(self.comment_input)
        add_btn = QPushButton(t("test_case.comment_send"))
        add_btn.setMinimumHeight(35)
        add_btn.clicked.connect(self.add_comment)
        add_layout.addWidget(add_btn)
        layout.addLayout(add_layout)
        return w

    def attachments_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(10, 10, 10, 10)
        self.attachment_list = QListWidget()
        self.attachment_list.setSpacing(5)
        layout.addWidget(self.attachment_list)

        btn_layout = QHBoxLayout()
        download_btn = QPushButton("Download")
        download_btn.setIcon(_icon("download", C_BLUE, 14))
        download_btn.setMinimumHeight(40)
        download_btn.clicked.connect(self.download_attachment)
        btn_layout.addWidget(download_btn)

        if self.role in ("owner", "editor"):
            attach_btn = QPushButton(t("test_case.attachment_add"))
            attach_btn.setMinimumHeight(40)
            attach_btn.clicked.connect(self.add_attachment)
            btn_layout.addWidget(attach_btn)
            remove_btn = QPushButton(t("test_case.attachment_remove"))
            remove_btn.setMinimumHeight(40)
            remove_btn.clicked.connect(self.remove_attachment)
            btn_layout.addWidget(remove_btn)

        layout.addLayout(btn_layout)
        return w

    # ── Background loading ────────────────────────────────────────────

    def _start_loading(self):
        if self._loader is not None:
            try:
                self._loader.result.disconnect()
                self._loader.error.disconnect()
            except Exception:
                pass
            if not hasattr(self, '_old_loaders'):
                self._old_loaders = []
            if self._loader.isRunning():
                self._old_loaders.append(self._loader)

        if hasattr(self, '_old_loaders'):
            self._old_loaders = [t for t in self._old_loaders if t.isRunning()]

        for i in reversed(range(self.details_layout.count())):
            w = self.details_layout.itemAt(i).widget()
            if w:
                w.setParent(None)
        placeholder = QLabel("Loading...")
        placeholder.setAlignment(Qt.AlignCenter)
        placeholder.setStyleSheet("color: #848D97; font-size: 11pt; padding: 20px;")
        self.details_layout.addWidget(placeholder)

        self._loader = DataLoaderThread(self._fetch_all)
        self._loader.result.connect(self._on_data_loaded)
        self._loader.error.connect(lambda e: print(f"Details load error: {e}"))
        self._loader.start()

    def _fetch_all(self):
        return {
            "tc":          get_test_case_details(self.test_id),
            "executions":  get_executions(self.test_id),
            "comments":    get_comments(self.test_id),
            "attachments": get_attachments(self.test_id),
        }

    def _on_data_loaded(self, data):
        for i in reversed(range(self.details_layout.count())):
            w = self.details_layout.itemAt(i).widget()
            if w:
                w.setParent(None)

        tc = data["tc"]
        if tc:
            priority_colors = {"low": "#238636", "medium": "#FFA657",
                               "high": "#F85149", "critical": "#DA3633"}
            status_colors   = {"draft": "#848D97", "active": "#238636",
                               "deprecated": "#F85149"}
            priority = tc[6] or "medium"
            status   = tc[7] or "draft"

            self.add_detail(t("test_case.title_label").rstrip(":"), tc[2])
            self.add_detail(t("test_case.desc_label").rstrip(":"), tc[3])
            self.add_detail(t("test_case.steps_label").rstrip(":"), tc[4])
            self.add_detail(t("test_case.expected_label").rstrip(":"), tc[5])
            self.add_detail(t("test_case.priority_label").rstrip(":"),
                f'<span style="color:{priority_colors.get(priority,"#FFA657")};'
                f'font-weight:bold;">{priority.upper()}</span>', is_html=True)
            self.add_detail(t("test_case.status_label").rstrip(":"),
                f'<span style="color:{status_colors.get(status,"#848D97")};'
                f'font-weight:bold;">{status.upper()}</span>', is_html=True)
            self.add_detail(t("test_case.tags_label").rstrip(":"), tc[10])
            self.add_detail("Created by", tc[12])
            self.add_detail("Created at", str(tc[9])[:19])

        self.all_executions = data["executions"]
        self.filter_executions(t("common.all"))

        self.comment_list.clear()
        comments = data["comments"]
        if not comments:
            item = QListWidgetItem(t("test_case.no_comments"))
            item.setFlags(Qt.ItemIsEnabled)
            self.comment_list.addItem(item)
        else:
            for c in comments:
                self.comment_list.addItem(f"{c[5]}  {str(c[4])[:19]}\n{c[3]}")

        self.attachment_list.clear()
        attachments = data["attachments"]
        if not attachments:
            item = QListWidgetItem(t("test_case.no_attachments"))
            item.setFlags(Qt.ItemIsEnabled)
            self.attachment_list.addItem(item)
        else:
            for att_id, filename, uploaded_by, uploaded_at, filepath in attachments:
                exists = filepath and os.path.exists(filepath)
                item = QListWidgetItem(
                    f"{filename}\n{uploaded_by}  {str(uploaded_at)[:19]}"
                )
                item.setIcon(_icon("paperclip" if exists else "triangle-alert",
                                   C_MUTED if exists else C_ORANGE, 14))
                item.setData(Qt.UserRole, (att_id, filepath))
                self.attachment_list.addItem(item)

    def load_data(self):
        self._start_loading()

    def filter_executions(self, filter_type):
        self.exec_list.clear()
        all_label = t("common.all")
        executions = (self.all_executions if filter_type == all_label
                      else [ex for ex in self.all_executions if ex[3] == filter_type])
        if not executions:
            item = QListWidgetItem(t("test_case.no_executions") if filter_type == all_label
                                   else f"No {filter_type} executions")
            item.setFlags(Qt.ItemIsEnabled)
            self.exec_list.addItem(item)
        else:
            for ex in executions:
                duration_text = f" | {ex[7]}s" if ex[7] else ""
                notes_preview = (ex[4][:80] + "...") if ex[4] and len(ex[4]) > 80 else (ex[4] or "No notes")
                _ei = QListWidgetItem(
                    f"{ex[3].upper()} by {ex[6]} on {str(ex[5])[:19]}{duration_text}\n"
                    f"Notes: {notes_preview}"
                )
                _ei.setIcon(_res_icon(ex[3], 16))
                self.exec_list.addItem(_ei)

    def add_detail(self, label, value, is_html=False):
        frame = QFrame()
        frame.setFrameShape(QFrame.StyledPanel)
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(10, 10, 10, 10)
        lbl = QLabel(f"<b>{label}:</b>")
        lbl.setStyleSheet("color: #58A6FF; font-size: 13px;")
        fl.addWidget(lbl)
        val = QLabel(str(value) if value else "N/A")
        val.setWordWrap(True)
        val.setStyleSheet("padding: 5px; color: #E6EDF3;")
        if is_html:
            val.setTextFormat(Qt.RichText)
        fl.addWidget(val)
        self.details_layout.addWidget(frame)

    def edit_test(self):
        tc = get_test_case_details(self.test_id)
        if tc:
            dlg = TestCaseDialog(tc[1], self.user_id, self.test_id, self)
            if dlg.exec() == QDialog.Accepted:
                self.load_data()

    def duplicate_test(self):
        tc = get_test_case_details(self.test_id)
        if tc:
            reply = QMessageBox.question(self, t("test_case.duplicate_button"),
                                         t("test_case.duplicate_confirm"),
                                         QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                create_test_case(tc[1], f"{tc[2]} (Copy)", tc[3], tc[4],
                                 tc[5], tc[6], tc[10], self.user_id)
                QMessageBox.information(self, t("common.success"),
                                        t("test_case.duplicate_success"))
                self.accept()

    def execute_test(self):
        dlg = ExecuteTestDialog(self.test_id, self.user_id, self)
        if dlg.exec() == QDialog.Accepted:
            self.load_data()

    def export_test(self):
        tc = get_test_case_details(self.test_id)
        if tc:
            filename, _ = QFileDialog.getSaveFileName(
                self, t("test_case.export_button"), f"{tc[2]}.txt",
                "Text Files (*.txt);;All Files (*)")
            if filename:
                try:
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(f"Test Case: {tc[2]}\n{'='*50}\n\n")
                        f.write(f"Description: {tc[3] or 'N/A'}\n\n")
                        f.write(f"Steps:\n{tc[4] or 'N/A'}\n\n")
                        f.write(f"Expected Result:\n{tc[5] or 'N/A'}\n\n")
                        f.write(f"Priority: {tc[6]}\nStatus: {tc[7]}\nTags: {tc[10] or 'None'}\n")
                    QMessageBox.information(self, t("common.success"),
                                            t("test_case.export_success"))
                except Exception as e:
                    QMessageBox.warning(self, t("common.error"),
                                        t("common.export_failed", error=str(e)))

    def add_comment(self):
        text = self.comment_input.text().strip()
        if text:
            add_comment(self.test_id, self.user_id, text)
            self.comment_input.clear()
            self.load_data()

    def add_attachment(self):
        source, _ = QFileDialog.getOpenFileName(
            self, t("test_case.attachment_add"), "", "All Files (*)")
        if source:
            import shutil, pathlib
            store_dir = pathlib.Path("attachments") / str(self.test_id)
            store_dir.mkdir(parents=True, exist_ok=True)
            dest = store_dir / os.path.basename(source)
            counter = 1
            while dest.exists():
                stem, suffix = os.path.splitext(os.path.basename(source))
                dest = store_dir / f"{stem}_{counter}{suffix}"
                counter += 1
            shutil.copy2(source, dest)
            add_attachment(self.test_id, os.path.basename(source), self.user_id, str(dest))
            self.load_data()
            QMessageBox.information(self, t("common.success"),
                                    t("test_case.attachment_success"))

    def download_attachment(self):
        item = self.attachment_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            QMessageBox.warning(self, t("common.no_selection"),
                                t("test_case.attachment_no_selection"))
            return
        att_id, filepath = item.data(Qt.UserRole)
        if not filepath or not os.path.exists(filepath):
            QMessageBox.warning(self, "Not Found",
                "File not found on disk.\n\nIt may have been attached before download support was added.")
            return
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Save Attachment As", os.path.basename(filepath), "All Files (*)")
        if save_path:
            import shutil
            shutil.copy2(filepath, save_path)
            QMessageBox.information(self, t("common.success"), f"Saved to:\n{save_path}")

    def remove_attachment(self):
        item = self.attachment_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            QMessageBox.warning(self, t("common.no_selection"),
                                t("test_case.attachment_no_selection"))
            return
        reply = QMessageBox.question(self, t("common.confirm"),
                                     t("test_case.attachment_confirm"),
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            att_id, filepath = item.data(Qt.UserRole)
            remove_attachment(att_id)
            self.load_data()


# ----------------------- EXECUTE TEST DIALOG -----------------------
class ExecuteTestDialog(QDialog):
    def __init__(self, test_id, user_id, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.test_id = test_id
        self.user_id = user_id

        self.setWindowTitle(t("execute.title"))
        self.setFixedSize(500, 450)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        title_label = QLabel(t("execute.title"))
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #58A6FF;")
        layout.addWidget(title_label)

        layout.addWidget(QLabel(t("execute.result_label")))
        self.result = QComboBox()
        self.result.addItems(["passed", "failed", "blocked", "skipped"])
        self.result.setMinimumHeight(35)
        layout.addWidget(self.result)

        layout.addWidget(QLabel(t("execute.duration_label")))
        self.duration = QSpinBox()
        self.duration.setRange(0, 36000)
        self.duration.setMinimumHeight(35)
        layout.addWidget(self.duration)

        quick_layout = QHBoxLayout()
        quick_layout.setSpacing(5)
        for seconds, label in [(30, "30s"), (60, "1m"), (300, "5m"), (600, "10m")]:
            btn = QPushButton(label)
            btn.setMinimumHeight(35)
            btn.setMinimumWidth(60)
            btn.clicked.connect(lambda checked, s=seconds: self.duration.setValue(s))
            quick_layout.addWidget(btn)
        layout.addLayout(quick_layout)

        layout.addWidget(QLabel(t("execute.notes_label")))
        self.notes = QTextEdit()
        self.notes.setPlaceholderText(t("execute.notes_placeholder"))
        layout.addWidget(self.notes)

        btn_layout = QHBoxLayout()
        back_btn = QPushButton(t("nav.back"))
        back_btn.setMinimumHeight(35)
        back_btn.clicked.connect(self.reject)
        btn_layout.addWidget(back_btn)
        btn_layout.addStretch()
        cancel_btn = QPushButton(t("common.cancel"))
        cancel_btn.setMinimumHeight(35)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        save_btn = QPushButton(t("execute.save_button"))
        save_btn.setMinimumHeight(35)
        save_btn.setStyleSheet("background-color: #238636; color: white; border-color: #2EA043;")
        save_btn.clicked.connect(self.save)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

    def save(self):
        add_execution(self.test_id, self.user_id, self.result.currentText(),
                      self.notes.toPlainText().strip(), self.duration.value())
        self.accept()


# ----------------------- BULK OPERATIONS DIALOG -----------------------
class BulkOperationsDialog(QDialog):
    def __init__(self, project_id, user_id, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.project_id = project_id
        self.user_id = user_id

        self.setWindowTitle(t("bulk.title"))
        self.setMinimumSize(600, 550)
        self.resize(650, 600)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        title_label = QLabel(t("bulk.title"))
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #58A6FF;")
        layout.addWidget(title_label)
        layout.addWidget(QLabel(t("bulk.info")))

        layout.addWidget(QLabel(t("bulk.operation_label")))
        self.operation = QComboBox()
        self.operation.addItems([
            t("bulk.op_priority"), t("bulk.op_status"),
            t("bulk.op_tag"), t("bulk.op_export"), t("bulk.op_delete")
        ])
        self.operation.setMinimumHeight(35)
        layout.addWidget(self.operation)

        filter_frame = QFrame()
        filter_frame.setFrameShape(QFrame.StyledPanel)
        filter_layout = QVBoxLayout(filter_frame)
        filter_layout.addWidget(QLabel(f"<b>{t('bulk.filter_label')}</b>"))

        self.filter_status = QComboBox()
        self.filter_status.addItems([t("common.all"), "draft", "active", "deprecated"])
        self.filter_status.setMinimumHeight(35)
        self.filter_status.setMinimumWidth(200)
        filter_layout.addWidget(QLabel(t("bulk.filter_status")))
        filter_layout.addWidget(self.filter_status)

        self.filter_priority = QComboBox()
        self.filter_priority.addItems([t("common.all"), "low", "medium", "high", "critical"])
        self.filter_priority.setMinimumHeight(35)
        self.filter_priority.setMinimumWidth(200)
        filter_layout.addWidget(QLabel(t("bulk.filter_priority")))
        filter_layout.addWidget(self.filter_priority)
        layout.addWidget(filter_frame)

        btn_layout = QHBoxLayout()
        back_btn = QPushButton(t("nav.back"))
        back_btn.setMinimumHeight(40)
        back_btn.clicked.connect(self.reject)
        btn_layout.addWidget(back_btn)
        execute_btn = QPushButton(t("bulk.execute_button"))
        execute_btn.setMinimumHeight(40)
        execute_btn.setStyleSheet("background-color: #238636; color: white; border-color: #2EA043;")
        execute_btn.clicked.connect(self.execute_operation)
        btn_layout.addWidget(execute_btn)
        layout.addLayout(btn_layout)

    def execute_operation(self):
        operation = self.operation.currentText()
        all_label = t("common.all")
        status   = None if self.filter_status.currentText()   == all_label else self.filter_status.currentText()
        priority = None if self.filter_priority.currentText() == all_label else self.filter_priority.currentText()

        test_cases = get_test_cases(self.project_id, status, priority)
        if not test_cases:
            QMessageBox.warning(self, t("common.warning"), t("bulk.no_tests"))
            return

        reply = QMessageBox.question(self, t("common.confirm"),
                                     t("bulk.confirm_msg", operation=operation, count=len(test_cases)),
                                     QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return

        if operation == t("bulk.op_priority"):
            new_priority, ok = QInputDialog.getItem(
                self, t("bulk.op_priority"), t("bulk.priority_prompt"),
                ["low", "medium", "high", "critical"], 1, False)
            if ok:
                for tc in test_cases:
                    update_test_case_priority(tc[0], new_priority)
                QMessageBox.information(self, t("common.success"),
                                        t("bulk.success_updated", count=len(test_cases)))
                self.accept()

        elif operation == t("bulk.op_status"):
            new_status, ok = QInputDialog.getItem(
                self, t("bulk.op_status"), t("bulk.status_prompt"),
                ["draft", "active", "deprecated"], 1, False)
            if ok:
                for tc in test_cases:
                    update_test_case_status(tc[0], new_status)
                QMessageBox.information(self, t("common.success"),
                                        t("bulk.success_updated", count=len(test_cases)))
                self.accept()

        elif operation == t("bulk.op_tag"):
            tag, ok = QInputDialog.getText(self, t("bulk.op_tag"), t("bulk.tag_prompt"))
            if ok and tag:
                for tc in test_cases:
                    add_tag_to_test_case(tc[0], tag)
                QMessageBox.information(self, t("common.success"),
                                        t("bulk.success_tagged", count=len(test_cases)))
                self.accept()

        elif operation == t("bulk.op_export"):
            filename, _ = QFileDialog.getSaveFileName(
                self, t("bulk.op_export"), "test_cases_export.txt",
                "Text Files (*.txt);;All Files (*)")
            if filename:
                try:
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(f"Test Cases Export - {datetime.now()}\n{'='*80}\n\n")
                        for tc in test_cases:
                            details = get_test_case_details(tc[0])
                            if details:
                                f.write(f"Title: {details[2]}\nPriority: {details[6]} | Status: {details[7]}\n")
                                f.write(f"Description: {details[3] or 'N/A'}\nSteps: {details[4] or 'N/A'}\n")
                                f.write(f"Expected: {details[5] or 'N/A'}\n{'-'*80}\n\n")
                    QMessageBox.information(self, t("common.success"),
                                            t("bulk.success_updated", count=len(test_cases)))
                    self.accept()
                except Exception as e:
                    QMessageBox.warning(self, t("common.error"),
                                        t("common.export_failed", error=str(e)))

        elif operation == t("bulk.op_delete"):
            for tc in test_cases:
                delete_test_case(tc[0])
            QMessageBox.information(self, t("common.success"),
                                    t("bulk.success_deleted", count=len(test_cases)))
            self.accept()


# ----------------------- PROJECT ACCESS DIALOG -----------------------
class ProjectAccessDialog(QDialog):
    def __init__(self, project_id, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.project_id = project_id
        self.setWindowTitle(t("access.title"))
        self.setFixedSize(650, 550)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel(t("access.title"))
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #58A6FF;")
        layout.addWidget(title)

        self.member_list = QListWidget()
        self.member_list.setSpacing(5)
        layout.addWidget(self.member_list)

        add_frame = QFrame()
        add_frame.setFrameShape(QFrame.StyledPanel)
        add_layout = QVBoxLayout(add_frame)
        add_layout.addWidget(QLabel(f"<b>{t('access.add_title')}</b>"))

        search_layout = QHBoxLayout()
        self.search_user = QLineEdit()
        self.search_user.setPlaceholderText(t("access.search_placeholder"))
        self.search_user.setMinimumHeight(35)
        self.search_user.textChanged.connect(self.search_users)
        search_layout.addWidget(self.search_user)
        self.add_btn = QPushButton(t("access.add_button"))
        self.add_btn.setMinimumHeight(35)
        self.add_btn.clicked.connect(self.add_member)
        search_layout.addWidget(self.add_btn)
        add_layout.addLayout(search_layout)

        self.search_results = QListWidget()
        self.search_results.setMaximumHeight(100)
        self.search_results.hide()
        add_layout.addWidget(self.search_results)
        layout.addWidget(add_frame)

        btn_layout = QHBoxLayout()
        back_btn = QPushButton(t("nav.back"))
        back_btn.setMinimumHeight(40)
        back_btn.clicked.connect(self.accept)
        btn_layout.addWidget(back_btn)
        btn_layout.addStretch()
        save_btn = QPushButton(t("profile.save_button"))
        save_btn.setMinimumHeight(40)
        save_btn.setStyleSheet("background-color: #238636; color: white; border-color: #2EA043;")
        save_btn.clicked.connect(self.save)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

        self.load_members()

    def load_members(self):
        self.member_list.clear()
        for uid, username, email, role, joined in get_project_members(self.project_id):
            item_widget = QWidget()
            item_layout = QHBoxLayout(item_widget)
            item_layout.setContentsMargins(5, 5, 5, 5)
            info = QLabel(f"<b>{username}</b><br/>{email or 'No email'}")
            info.setMinimumWidth(250)
            info.setWordWrap(True)
            item_layout.addWidget(info)
            role_combo = QComboBox()
            role_combo.addItems(["owner", "editor", "viewer"])
            role_combo.setCurrentText(role)
            role_combo.setProperty("user_id", uid)
            role_combo.setMinimumHeight(30)
            item_layout.addWidget(role_combo)
            remove_btn = QPushButton(t("access.remove_button"))
            remove_btn.setMinimumHeight(30)
            remove_btn.clicked.connect(lambda checked, u=uid: self.remove_member(u))
            item_layout.addWidget(remove_btn)
            list_item = QListWidgetItem(self.member_list)
            list_item.setSizeHint(QSize(600, 70))
            self.member_list.addItem(list_item)
            self.member_list.setItemWidget(list_item, item_widget)

    def search_users(self, query):
        if len(query) < 2:
            self.search_results.hide()
            return
        self.search_results.clear()
        results = search_users(query)
        if not results:
            item = QListWidgetItem(t("access.no_users"))
            item.setFlags(Qt.ItemIsEnabled)
            self.search_results.addItem(item)
        else:
            for uid, username, email in results:
                item = QListWidgetItem(f"{username}  {email or '—'}")
                item.setData(Qt.UserRole, uid)
                self.search_results.addItem(item)
        self.search_results.show()

    def add_member(self):
        item = self.search_results.currentItem()
        if item and item.data(Qt.UserRole):
            uid = item.data(Qt.UserRole)
            if add_project_member(self.project_id, uid):
                self.load_members()
                self.search_user.clear()
                self.search_results.hide()
                QMessageBox.information(self, t("common.success"), t("access.add_success"))
            else:
                QMessageBox.warning(self, t("common.error"), t("access.already_member"))

    def remove_member(self, user_id):
        reply = QMessageBox.question(self, t("common.confirm"), t("access.remove_confirm"),
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            remove_project_member(self.project_id, user_id)
            self.load_members()
            QMessageBox.information(self, t("common.success"), t("access.remove_success"))

    def save(self):
        for i in range(self.member_list.count()):
            widget = self.member_list.itemWidget(self.member_list.item(i))
            if widget:
                combo = widget.findChild(QComboBox)
                if combo:
                    set_project_role(self.project_id, combo.property("user_id"), combo.currentText())
        QMessageBox.information(self, t("common.success"), t("access.save_success"))


# ----------------------- STATISTICS DIALOG -----------------------
class StatisticsDialog(QDialog):
    def __init__(self, project_id, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.project_id = project_id
        self.setWindowTitle(t("statistics.title"))
        self.setFixedSize(600, 550)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel(t("statistics.title"))
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #58A6FF;")
        layout.addWidget(title)

        stats = get_project_statistics(project_id)

        total_frame = QFrame()
        total_frame.setFrameShape(QFrame.StyledPanel)
        tl = QVBoxLayout(total_frame)
        total_label = QLabel(f"<h2 style='color: #58A6FF;'>{stats['total']}</h2>")
        total_label.setAlignment(Qt.AlignCenter)
        tl.addWidget(total_label)
        total_text = QLabel(t("statistics.total_label"))
        total_text.setAlignment(Qt.AlignCenter)
        tl.addWidget(total_text)
        layout.addWidget(total_frame)

        stats_tabs = QTabWidget()
        stats_tabs.addTab(self.create_status_tab(stats), t("statistics.tab_status"))
        stats_tabs.addTab(self.create_priority_tab(stats), t("statistics.tab_priority"))
        stats_tabs.addTab(self.create_execution_tab(stats), t("statistics.tab_executions"))
        layout.addWidget(stats_tabs)

        export_btn = QPushButton(t("statistics.export_button"))
        export_btn.setMinimumHeight(40)
        export_btn.clicked.connect(lambda: self.export_report(stats))
        layout.addWidget(export_btn)
        layout.addStretch()

        back_btn = QPushButton(t("nav.back"))
        back_btn.setMinimumHeight(40)
        back_btn.clicked.connect(self.accept)
        layout.addWidget(back_btn)

    def create_status_tab(self, stats):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(10, 10, 10, 10)
        frame = QFrame()
        frame.setFrameShape(QFrame.StyledPanel)
        fl = QVBoxLayout(frame)
        for status, count in stats['by_status'].items():
            fl.addWidget(QLabel(f"  · {status.capitalize()}: {count}"))
        layout.addWidget(frame)
        layout.addStretch()
        return w

    def create_priority_tab(self, stats):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(10, 10, 10, 10)
        frame = QFrame()
        frame.setFrameShape(QFrame.StyledPanel)
        fl = QVBoxLayout(frame)
        for priority, count in stats['by_priority'].items():
            fl.addWidget(QLabel(f"  · {priority.capitalize()}: {count}"))
        layout.addWidget(frame)
        layout.addStretch()
        return w

    def create_execution_tab(self, stats):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(10, 10, 10, 10)
        if stats['by_result']:
            frame = QFrame()
            frame.setFrameShape(QFrame.StyledPanel)
            fl = QVBoxLayout(frame)
            total_exec = sum(stats['by_result'].values())
            fl.addWidget(QLabel(f"<b>{t('statistics.total_executions')} {total_exec}</b>"))
            for result, count in stats['by_result'].items():
                pct = (count / total_exec * 100) if total_exec > 0 else 0
                fl.addWidget(QLabel(f"  {result.capitalize()}:  {count}  ({pct:.1f}%)"))
            layout.addWidget(frame)
        else:
            layout.addWidget(QLabel(t("statistics.no_execution_data")))
        layout.addStretch()
        return w

    def export_report(self, stats):
        filename, _ = QFileDialog.getSaveFileName(
            self, t("statistics.export_button"),
            f"project_stats_{datetime.now().strftime('%Y%m%d')}.txt",
            "Text Files (*.txt);;All Files (*)")
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(f"Project Statistics Report\nGenerated: {datetime.now()}\n{'='*60}\n\n")
                    f.write(f"Total Test Cases: {stats['total']}\n\nBy Status:\n")
                    for s, c in stats['by_status'].items():
                        f.write(f"  {s}: {c}\n")
                    f.write("\nBy Priority:\n")
                    for p, c in stats['by_priority'].items():
                        f.write(f"  {p}: {c}\n")
                    if stats['by_result']:
                        f.write("\nExecution Results:\n")
                        for r, c in stats['by_result'].items():
                            f.write(f"  {r}: {c}\n")
                QMessageBox.information(self, t("common.success"), t("statistics.export_success"))
            except Exception as e:
                QMessageBox.warning(self, t("common.error"),
                                    t("common.export_failed", error=str(e)))


# ----------------------- ACTIVITY LOG DIALOG -----------------------
class ActivityLogDialog(QDialog):
    def __init__(self, project_id, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.project_id = project_id
        self.setWindowTitle(t("activity.title"))
        self.resize(650, 500)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel(t("activity.title"))
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #58A6FF;")
        layout.addWidget(title)

        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel(t("activity.filter_label")))
        self.activity_filter = QComboBox()
        self.activity_filter.addItems([
            t("activity.filter_all"), t("activity.filter_created"),
            t("activity.filter_updated"), t("activity.filter_deleted"),
            t("activity.filter_executed")
        ])
        self.activity_filter.setMinimumHeight(35)
        self.activity_filter.currentTextChanged.connect(self.filter_activities)
        filter_layout.addWidget(self.activity_filter)
        filter_layout.addStretch()
        refresh_btn = QPushButton(t("nav.refresh"))
        refresh_btn.setMinimumHeight(35)
        refresh_btn.clicked.connect(self.load_log)
        filter_layout.addWidget(refresh_btn)
        layout.addLayout(filter_layout)

        self.log_list = QListWidget()
        self.log_list.setSpacing(5)
        layout.addWidget(self.log_list)

        back_btn = QPushButton(t("nav.back"))
        back_btn.setMinimumHeight(40)
        back_btn.clicked.connect(self.accept)
        layout.addWidget(back_btn)

        self.all_logs = []
        self.load_log()

    def load_log(self):
        self.all_logs = get_activity_log(self.project_id)
        self.filter_activities(self.activity_filter.currentText())

    def filter_activities(self, filter_type):
        self.log_list.clear()
        all_label = t("activity.filter_all")
        if filter_type == all_label:
            logs = self.all_logs
        else:
            filter_map = {
                t("activity.filter_created"): "create",
                t("activity.filter_updated"): "update",
                t("activity.filter_deleted"): "delete",
                t("activity.filter_executed"): "execute",
            }
            fw = filter_map.get(filter_type, "").lower()
            logs = [log for log in self.all_logs if fw in log[3].lower()]

        if not logs:
            item = QListWidgetItem(t("activity.no_activity") if filter_type == all_label
                                   else f"No {filter_type.lower()} activities")
            item.setFlags(Qt.ItemIsEnabled)
            self.log_list.addItem(item)
        else:
            for log in logs:
                self.log_list.addItem(f"{log[6]}  —  {log[3]}\n{log[4]}\n{str(log[5])[:19]}")


# ----------------------- TEST SUITE DIALOG -----------------------
class TestSuiteDialog(QDialog):
    def __init__(self, project_id, user_id, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.project_id = project_id
        self.user_id = user_id
        self.setWindowTitle(t("suites.title"))
        self.resize(700, 600)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel(t("suites.title"))
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #58A6FF;")
        layout.addWidget(title)
        layout.addWidget(QLabel(t("suites.info")))

        self.suite_list = QListWidget()
        self.suite_list.setSpacing(5)
        self.suite_list.itemDoubleClicked.connect(self.view_suite)
        layout.addWidget(self.suite_list)

        btn_layout = QHBoxLayout()
        for label_key, slot in [("suites.create_button", self.create_suite),
                                 ("suites.edit_button",   self.edit_suite),
                                 ("suites.delete_button", self.delete_suite)]:
            btn = QPushButton(t(label_key))
            btn.setMinimumHeight(40)
            btn.clicked.connect(slot)
            btn_layout.addWidget(btn)
        layout.addLayout(btn_layout)

        back_btn = QPushButton(t("nav.back"))
        back_btn.setMinimumHeight(40)
        back_btn.clicked.connect(self.accept)
        layout.addWidget(back_btn)

        self.load_suites()

    def load_suites(self):
        self.suite_list.clear()
        suites = get_test_suites(self.project_id)
        if not suites:
            item = QListWidgetItem(t("suites.no_suites"))
            item.setFlags(Qt.ItemIsEnabled)
            self.suite_list.addItem(item)
        else:
            for suite_id, name, description, test_count, created in suites:
                item = QListWidgetItem(
                    f"{name}\n{description[:60] if description else '—'}\n{test_count} test cases")
                item.setData(Qt.UserRole, suite_id)
                self.suite_list.addItem(item)

    def create_suite(self):
        name, ok = QInputDialog.getText(self, t("suites.create_button"), t("suites.name_prompt"))
        if ok and name:
            desc, ok2 = QInputDialog.getText(self, t("suites.create_button"), t("suites.desc_prompt"))
            if ok2:
                create_test_suite(self.project_id, name, desc, self.user_id)
                self.load_suites()
                QMessageBox.information(self, t("common.success"), t("suites.create_success"))

    def edit_suite(self):
        item = self.suite_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            QMessageBox.warning(self, t("common.no_selection"), t("suites.no_selection"))
            return
        QMessageBox.information(self, "Info", t("suites.editor_soon"))

    def delete_suite(self):
        item = self.suite_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            QMessageBox.warning(self, t("common.no_selection"), t("suites.no_selection_delete"))
            return
        reply = QMessageBox.question(self, t("common.confirm"), t("suites.delete_confirm"),
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            delete_test_suite(item.data(Qt.UserRole))
            self.load_suites()
            QMessageBox.information(self, t("common.success"), t("suites.delete_success"))

    def view_suite(self, item):
        if item.data(Qt.UserRole):
            QMessageBox.information(self, "Info", f"Viewing suite {item.data(Qt.UserRole)}")


# ----------------------- IMPORT DIALOG -----------------------
class ImportDialog(QDialog):
    def __init__(self, project_id, user_id, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.project_id = project_id
        self.user_id = user_id
        self.setWindowTitle(t("import.title"))
        self.setFixedSize(500, 400)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel(t("import.title"))
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #58A6FF;")
        layout.addWidget(title)
        layout.addWidget(QLabel(t("import.info")))

        format_frame = QFrame()
        format_frame.setFrameShape(QFrame.StyledPanel)
        format_layout = QVBoxLayout(format_frame)
        format_layout.addWidget(QLabel(f"<b>{t('import.format_label')}</b>"))
        self.format_group = QButtonGroup()
        for i, key in enumerate(["import.csv", "import.json", "import.txt"], 1):
            rb = QRadioButton(t(key))
            if i == 1:
                rb.setChecked(True)
            self.format_group.addButton(rb, i)
            format_layout.addWidget(rb)
        layout.addWidget(format_frame)

        file_frame = QFrame()
        file_frame.setFrameShape(QFrame.StyledPanel)
        file_layout = QVBoxLayout(file_frame)
        file_layout.addWidget(QLabel(f"<b>{t('import.file_label')}</b>"))
        file_select_layout = QHBoxLayout()
        self.file_path = QLineEdit()
        self.file_path.setPlaceholderText(t("import.no_file_placeholder"))
        self.file_path.setReadOnly(True)
        self.file_path.setMinimumHeight(35)
        file_select_layout.addWidget(self.file_path)
        browse_btn = QPushButton(t("import.browse"))
        browse_btn.setMinimumHeight(35)
        browse_btn.clicked.connect(self.browse_file)
        file_select_layout.addWidget(browse_btn)
        file_layout.addLayout(file_select_layout)
        layout.addWidget(file_frame)

        self.progress = QProgressBar()
        self.progress.setMinimumHeight(25)
        self.progress.hide()
        layout.addWidget(self.progress)
        layout.addStretch()

        btn_layout = QHBoxLayout()
        back_btn = QPushButton(t("nav.back"))
        back_btn.setMinimumHeight(40)
        back_btn.clicked.connect(self.reject)
        btn_layout.addWidget(back_btn)
        btn_layout.addStretch()
        cancel_btn = QPushButton(t("common.cancel"))
        cancel_btn.setMinimumHeight(40)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        import_btn = QPushButton(t("import.import_button"))
        import_btn.setMinimumHeight(40)
        import_btn.setStyleSheet("background-color: #238636; color: white; border-color: #2EA043;")
        import_btn.clicked.connect(self.import_file)
        btn_layout.addWidget(import_btn)
        layout.addLayout(btn_layout)

    def browse_file(self):
        filters = {1: "CSV Files (*.csv)", 2: "JSON Files (*.json)", 3: "Text Files (*.txt)"}
        filename, _ = QFileDialog.getOpenFileName(
            self, t("import.browse"), "", filters.get(self.format_group.checkedId(), "All Files (*)"))
        if filename:
            self.file_path.setText(filename)

    def import_file(self):
        if not self.file_path.text():
            QMessageBox.warning(self, t("common.warning"), t("import.no_file_msg"))
            return
        self.progress.show()
        self.progress.setValue(50)
        QTimer.singleShot(500, lambda: self.progress.setValue(100))
        QTimer.singleShot(600, self.import_complete)

    def import_complete(self):
        QMessageBox.information(self, t("common.success"), t("import.success"))
        self.accept()


# ----------------------- AI TEST GENERATOR -----------------------

def _get_ai_config_path():
    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "ai_config.json")


def load_ai_api_key():
    path = _get_ai_config_path()
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f).get("api_key", "")
    return ""


def save_ai_api_key(key):
    with open(_get_ai_config_path(), "w") as f:
        json.dump({"api_key": key}, f)


class AIWorker(QThread):
    finished = Signal(list)
    error    = Signal(str)

    def __init__(self, api_key, feature, project_name, count, priority, tags):
        super().__init__()
        self.api_key      = api_key
        self.feature      = feature
        self.project_name = project_name
        self.count        = count
        self.priority     = priority
        self.tags         = tags

    def run(self):
        try:
            import requests

            system_prompt = (
                "You are a senior QA engineer. "
                "Generate test cases and return ONLY a valid JSON array — "
                "no explanation, no markdown fences, no extra text. "
                "Each element must have exactly these keys: "
                "title, description, steps, expected, tags."
            )
            user_prompt = (
                f"Project: {self.project_name}\n"
                f"Feature / area to test: {self.feature}\n"
                f"Generate exactly {self.count} test case(s).\n"
                f"Default priority for all: {self.priority}\n"
                f"Suggested tags: {self.tags or 'none'}\n\n"
                "Rules:\n"
                "- steps must be a numbered list, each step on its own line\n"
                "- expected must describe a single clear pass condition\n"
                "- tags must be a comma-separated lowercase string\n\n"
                "Return JSON array only."
            )

            resp = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-3-5-sonnet-20241022",
                    "max_tokens": 4096,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
                timeout=90,
            )

            if resp.status_code != 200:
                self.error.emit(f"API returned {resp.status_code}:\n{resp.text[:400]}")
                return

            raw = resp.json()["content"][0]["text"].strip()
            raw = re.sub(r"^```[a-z]*\n?", "", raw)
            raw = re.sub(r"\n?```$", "", raw)

            cases = json.loads(raw)
            if not isinstance(cases, list):
                self.error.emit("AI did not return a JSON array.")
                return

            self.finished.emit(cases)

        except json.JSONDecodeError as e:
            self.error.emit(f"Could not parse AI response as JSON.\n\nDetails: {e}")
        except Exception as e:
            self.error.emit(str(e))


class AIApiKeyDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Anthropic API Key")
        self.setFixedSize(480, 220)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        layout.addWidget(QLabel("<b>Enter your Anthropic API key</b>"))
        info = QLabel("The key is saved locally in ai_config.json next to the application.")
        info.setStyleSheet("color: #848D97; font-size: 10pt;")
        info.setWordWrap(True)
        layout.addWidget(info)

        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("sk-ant-...")
        self.key_input.setEchoMode(QLineEdit.Password)
        self.key_input.setMinimumHeight(38)
        existing = load_ai_api_key()
        if existing:
            self.key_input.setText(existing)
        layout.addWidget(self.key_input)

        btn_row = QHBoxLayout()
        cancel = QPushButton(t("common.cancel"))
        cancel.clicked.connect(self.reject)
        btn_row.addWidget(cancel)
        save = QPushButton("Save & Continue")
        save.setStyleSheet("background-color: #238636; color: white; border-color: #2EA043;")
        save.setMinimumHeight(36)
        save.clicked.connect(self._save)
        btn_row.addWidget(save)
        layout.addLayout(btn_row)

    def _save(self):
        key = self.key_input.text().strip()
        if not key:
            QMessageBox.warning(self, t("common.error"), "Please enter an API key.")
            return
        save_ai_api_key(key)
        self.accept()

    def get_key(self):
        return self.key_input.text().strip()


class GeneratedCaseWidget(QFrame):
    def __init__(self, index, case_data, parent=None):
        super().__init__(parent)
        self.index     = index
        self.case_data = case_data

        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet(
            "background-color: #161B22; border: 1px solid #30363D; border-radius: 6px;")

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(8)

        header = QHBoxLayout()
        self.check = QCheckBox()
        self.check.setChecked(True)
        header.addWidget(self.check)

        self.title_edit = QLineEdit(case_data.get("title", ""))
        self.title_edit.setStyleSheet(
            "font-weight: bold; font-size: 11pt; border: none; background: transparent;")
        self.title_edit.setMinimumHeight(32)
        header.addWidget(self.title_edit, 1)

        self.priority_combo = QComboBox()
        self.priority_combo.addItems(["low", "medium", "high", "critical"])
        self.priority_combo.setFixedWidth(100)
        self.priority_combo.setMinimumHeight(28)
        header.addWidget(self.priority_combo)
        root.addLayout(header)

        self.detail_area = QWidget()
        detail_layout = QVBoxLayout(self.detail_area)
        detail_layout.setContentsMargins(0, 0, 0, 0)
        detail_layout.setSpacing(6)

        for label_text, key, height in [
            ("Description", "description", 50),
            ("Steps",        "steps",       90),
            ("Expected",     "expected",    50),
        ]:
            lbl = QLabel(label_text + ":")
            lbl.setStyleSheet("color: #58A6FF; font-size: 10pt;")
            detail_layout.addWidget(lbl)
            edit = QTextEdit(case_data.get(key, ""))
            edit.setFixedHeight(height)
            edit.setObjectName(f"field_{key}_{index}")
            detail_layout.addWidget(edit)

        tags_row = QHBoxLayout()
        tags_row.addWidget(QLabel(t("test_case.tags_label")))
        self.tags_edit = QLineEdit(case_data.get("tags", ""))
        self.tags_edit.setMinimumHeight(32)
        tags_row.addWidget(self.tags_edit)
        detail_layout.addLayout(tags_row)
        root.addWidget(self.detail_area)

        toggle_row = QHBoxLayout()
        toggle_row.addStretch()
        self.toggle_btn = QPushButton("Hide details")
        self.toggle_btn.setStyleSheet(
            "color: #848D97; border: none; background: transparent; font-size: 9.5pt;")
        self.toggle_btn.setFixedHeight(20)
        self.toggle_btn.clicked.connect(self._toggle)
        toggle_row.addWidget(self.toggle_btn)
        root.addLayout(toggle_row)

    def _toggle(self):
        visible = self.detail_area.isVisible()
        self.detail_area.setVisible(not visible)
        self.toggle_btn.setText("Show details" if visible else "Hide details")

    def is_selected(self):
        return self.check.isChecked()

    def get_data(self):
        steps_field    = self.detail_area.findChild(QTextEdit, f"field_steps_{self.index}")
        desc_field     = self.detail_area.findChild(QTextEdit, f"field_description_{self.index}")
        expected_field = self.detail_area.findChild(QTextEdit, f"field_expected_{self.index}")
        return {
            "title":       self.title_edit.text().strip(),
            "description": desc_field.toPlainText().strip()    if desc_field     else "",
            "steps":       steps_field.toPlainText().strip()   if steps_field    else "",
            "expected":    expected_field.toPlainText().strip() if expected_field else "",
            "priority":    self.priority_combo.currentText(),
            "tags":        self.tags_edit.text().strip(),
        }


class AITestGeneratorDialog(QDialog):
    def __init__(self, project_id, project_name, user_id, parent=None):
        super().__init__(parent)
        self.project_id   = project_id
        self.project_name = project_name
        self.user_id      = user_id
        self._worker      = None
        self._cards       = []

        self.setWindowTitle("AI Test Generator")
        self.resize(860, 700)

        root = QVBoxLayout(self)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        # Top bar
        top_bar = QFrame()
        top_bar.setStyleSheet("background-color: #161B22; border-bottom: 1px solid #30363D;")
        top_bar.setFixedHeight(56)
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(16, 0, 16, 0)
        title_lbl = QLabel("AI Test Generator")
        title_lbl.setStyleSheet("font-size: 15pt; font-weight: bold; color: #58A6FF;")
        top_layout.addWidget(title_lbl)
        top_layout.addStretch()
        key_btn = QPushButton("API Key")
        key_btn.setFixedHeight(30)
        key_btn.setStyleSheet("color: #848D97; border: 1px solid #30363D;")
        key_btn.clicked.connect(self._edit_api_key)
        top_layout.addWidget(key_btn)
        root.addWidget(top_bar)

        # Body
        body = QHBoxLayout()
        body.setSpacing(0)
        body.setContentsMargins(0, 0, 0, 0)

        # Left panel
        left = QFrame()
        left.setFixedWidth(280)
        left.setStyleSheet("background-color: #0D1117; border-right: 1px solid #30363D;")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(12)

        left_layout.addWidget(QLabel("<b>Project</b>"))
        proj_lbl = QLabel(project_name)
        proj_lbl.setStyleSheet("color: #848D97; font-size: 10pt;")
        proj_lbl.setWordWrap(True)
        left_layout.addWidget(proj_lbl)

        left_layout.addWidget(QLabel("<b>Feature / area to test</b>"))
        self.feature_input = QTextEdit()
        self.feature_input.setPlaceholderText(
            "e.g. User login with 2FA\n\n"
            "Be specific — the more detail you provide, "
            "the better the generated cases.")
        self.feature_input.setFixedHeight(130)
        left_layout.addWidget(self.feature_input)

        left_layout.addWidget(QLabel("Number of test cases"))
        self.count_spin = QSpinBox()
        self.count_spin.setRange(1, 20)
        self.count_spin.setValue(5)
        self.count_spin.setMinimumHeight(34)
        left_layout.addWidget(self.count_spin)

        left_layout.addWidget(QLabel("Default priority"))
        self.priority_combo = QComboBox()
        self.priority_combo.addItems(["low", "medium", "high", "critical"])
        self.priority_combo.setCurrentText("medium")
        self.priority_combo.setMinimumHeight(34)
        left_layout.addWidget(self.priority_combo)

        left_layout.addWidget(QLabel(t("test_case.tags_label")))
        self.tags_input = QLineEdit()
        self.tags_input.setPlaceholderText(t("test_case.tags_placeholder"))
        self.tags_input.setMinimumHeight(34)
        left_layout.addWidget(self.tags_input)

        left_layout.addStretch()

        self.generate_btn = QPushButton("Generate")
        self.generate_btn.setMinimumHeight(42)
        self.generate_btn.setStyleSheet(
            "background-color: #238636; color: white; "
            "border-color: #2EA043; font-size: 11pt; font-weight: bold;")
        self.generate_btn.clicked.connect(self._generate)
        left_layout.addWidget(self.generate_btn)
        body.addWidget(left)

        # Right panel
        right = QWidget()
        right.setStyleSheet("background-color: #0D1117;")
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(16, 16, 16, 12)
        right_layout.setSpacing(10)

        self.status_lbl = QLabel("Configure options and click Generate.")
        self.status_lbl.setStyleSheet("color: #848D97; font-size: 10pt;")
        right_layout.addWidget(self.status_lbl)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(4)
        self.progress.setTextVisible(False)
        self.progress.hide()
        right_layout.addWidget(self.progress)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border: none;")
        self.cards_container = QWidget()
        self.cards_layout    = QVBoxLayout(self.cards_container)
        self.cards_layout.setSpacing(8)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_layout.addStretch()
        scroll.setWidget(self.cards_container)
        right_layout.addWidget(scroll)

        footer = QHBoxLayout()
        self.select_all_btn = QPushButton("Select All")
        self.select_all_btn.setFixedHeight(34)
        self.select_all_btn.clicked.connect(lambda: self._set_all(True))
        self.select_all_btn.setEnabled(False)
        footer.addWidget(self.select_all_btn)

        self.deselect_btn = QPushButton("Deselect All")
        self.deselect_btn.setFixedHeight(34)
        self.deselect_btn.clicked.connect(lambda: self._set_all(False))
        self.deselect_btn.setEnabled(False)
        footer.addWidget(self.deselect_btn)

        footer.addStretch()

        close_btn = QPushButton(t("common.close"))
        close_btn.setFixedHeight(34)
        close_btn.clicked.connect(self.reject)
        footer.addWidget(close_btn)

        self.save_btn = QPushButton("Save Selected")
        self.save_btn.setMinimumHeight(34)
        self.save_btn.setStyleSheet(
            "background-color: #238636; color: white; border-color: #2EA043;")
        self.save_btn.clicked.connect(self._save_selected)
        self.save_btn.setEnabled(False)
        footer.addWidget(self.save_btn)

        right_layout.addLayout(footer)
        body.addWidget(right, 1)
        root.addLayout(body)

    def _edit_api_key(self):
        AIApiKeyDialog(self).exec()

    def _set_all(self, state):
        for card in self._cards:
            card.check.setChecked(state)

    def _clear_cards(self):
        for card in self._cards:
            card.setParent(None)
        self._cards.clear()
        while self.cards_layout.count() > 1:
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _set_busy(self, busy):
        self.generate_btn.setEnabled(not busy)
        self.generate_btn.setText("Generating…" if busy else "Generate")
        if busy:
            self.progress.show()
        else:
            self.progress.hide()

    def _generate(self):
        api_key = load_ai_api_key()
        if not api_key:
            dlg = AIApiKeyDialog(self)
            if dlg.exec() != QDialog.Accepted:
                return
            api_key = dlg.get_key()

        feature = self.feature_input.toPlainText().strip()
        if not feature:
            QMessageBox.warning(self, t("common.error"), "Please describe the feature to test.")
            return

        if self._worker is not None and self._worker.isRunning():
            try:
                self._worker.finished.disconnect()
                self._worker.error.disconnect()
            except Exception:
                pass
            self._worker.quit()
            self._worker.wait(500)
        self._worker = None

        self._clear_cards()
        self._set_busy(True)
        self.status_lbl.setText("Calling Anthropic API…")
        self.save_btn.setEnabled(False)
        self.select_all_btn.setEnabled(False)
        self.deselect_btn.setEnabled(False)

        self._worker = AIWorker(
            api_key=api_key,
            feature=feature,
            project_name=self.project_name,
            count=self.count_spin.value(),
            priority=self.priority_combo.currentText(),
            tags=self.tags_input.text().strip(),
        )
        self._worker.finished.connect(self._on_results)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_results(self, cases):
        self._set_busy(False)
        self._clear_cards()

        count = len(cases)
        self.status_lbl.setText(
            f"{count} test case{'s' if count != 1 else ''} generated. "
            "Review and edit below, then click Save Selected."
        )

        for i, case in enumerate(cases):
            card = GeneratedCaseWidget(i, case, self.cards_container)
            card.priority_combo.setCurrentText(self.priority_combo.currentText())
            self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)
            self._cards.append(card)

        self.save_btn.setEnabled(True)
        self.select_all_btn.setEnabled(True)
        self.deselect_btn.setEnabled(True)

    def _on_error(self, msg):
        self._set_busy(False)
        self.status_lbl.setText("Generation failed.")
        QMessageBox.critical(self, "AI Generator Error", msg)

    def _save_selected(self):
        selected = [c for c in self._cards if c.is_selected()]
        if not selected:
            QMessageBox.warning(self, t("common.warning"), "Select at least one test case to save.")
            return

        saved = 0
        errors = 0
        for card in selected:
            d = card.get_data()
            if not d["title"]:
                errors += 1
                continue
            try:
                create_test_case(
                    self.project_id,
                    d["title"], d["description"], d["steps"],
                    d["expected"], d["priority"], d["tags"], self.user_id,
                )
                saved += 1
            except Exception:
                errors += 1

        parts = [f"{saved} test case{'s' if saved != 1 else ''} saved"]
        if errors:
            parts.append(f"{errors} failed")
        msg = " · ".join(parts) + "."

        if saved:
            QMessageBox.information(self, t("common.success"), msg)
            for card in selected:
                card.check.setChecked(False)
        else:
            QMessageBox.warning(self, t("common.warning"), msg)


# ----------------------- MAIN WINDOW -----------------------
class MainWindow(QWidget):
    def __init__(self, user_id, username, project_id, session_token):
        super().__init__()
        self.user_id = user_id
        self.username = username
        self.project_id = project_id
        self.session_token = session_token
        self.role = get_user_role(user_id, project_id)

        if not self.role:
            QMessageBox.critical(None, t("common.error"), "Access denied to this project")
            sys.exit(1)

        project_info = get_project_info(project_id)
        self.project_name = project_info[1] if project_info else "Unknown"

        self.setWindowTitle(t("main.window_title", project=self.project_name))
        self.resize(1280, 780)

        root = QVBoxLayout(self)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        # ── Top toolbar ───────────────────────────────────────────────
        root.addWidget(self._build_toolbar())

        # ── Body: slim sidebar + content ──────────────────────────────
        body = QHBoxLayout()
        body.setSpacing(0)
        body.setContentsMargins(0, 0, 0, 0)
        body.addWidget(self._build_sidebar(), 0)
        body.addWidget(self._build_content_widget(), 1)
        root.addLayout(body)

        self._list_loader = None
        self.reload_tests()

        self._sync_timer = QTimer()
        self._sync_timer.timeout.connect(self._bg_sync)
        self._sync_timer.start(30000)
        i18n.on_lang_change(self._on_lang_change)

    def _on_lang_change(self, _lang):
        self.setWindowTitle(t("main.window_title", project=self.project_name))
        QTimer.singleShot(0, self.reload_tests)
        self.reload_tests()

    def _bg_sync(self):
        try:
            conn = get_connection()
            if hasattr(conn, 'sync'):
                conn.sync()
        except Exception:
            pass

    # ── Toolbar ───────────────────────────────────────────────────────
    def _build_toolbar(self):
        bar = QFrame()
        bar.setFixedHeight(52)
        bar.setStyleSheet(
            "background-color: #161B22;"
            "border-bottom: 1px solid #30363D;"
        )
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(4)

        # Logo icon
        icon_path = _asset("logo_icon.png")
        if _os.path.exists(icon_path):
            logo = QLabel()
            logo.setStyleSheet("background: transparent; border: none;")
            logo.setPixmap(QPixmap(icon_path).scaledToHeight(30, Qt.SmoothTransformation))
            layout.addWidget(logo)
            layout.addSpacing(8)

        # Project name label
        proj_lbl = QLabel(self.project_name)
        proj_lbl.setStyleSheet("font-size: 13pt; font-weight: bold; color: #E6EDF3;")
        layout.addWidget(proj_lbl)

        layout.addSpacing(20)

        # ── File menu ─────────────────────────────────────────────────
        file_menu = QMenu(self)
        file_menu.addAction(t("nav.back_to_projects"), self.back_to_projects)
        file_menu.addSeparator()
        file_menu.addAction(t("main.import"), self.import_tests)
        file_menu.addAction(t("main.export_all"), self.export_all)
        layout.addWidget(self._menu_button_icon("File", file_menu, "folder", C_BLUE))

        # ── Actions menu (owner/editor only) ──────────────────────────
        if self.role in ("owner", "editor"):
            actions_menu = QMenu(self)
            actions_menu.addAction(t("main.add_test"), self.add_test_case)
            actions_menu.addAction("AI Generate", self.show_ai_generator)
            actions_menu.addSeparator()
            actions_menu.addAction(t("main.bulk_ops"), self.bulk_operations)
            layout.addWidget(self._menu_button_icon("Actions", actions_menu, "zap", C_ORANGE))

        # ── View menu ─────────────────────────────────────────────────
        view_menu = QMenu(self)
        view_menu.addAction(t("main.statistics"), self.show_statistics)
        view_menu.addAction(t("main.activity_log"), self.show_activity)
        view_menu.addAction(t("main.test_suites"), self.show_suites)
        layout.addWidget(self._menu_button_icon("View", view_menu, "chart-bar-big", C_BLUE))

        # ── Project menu (owner only) ─────────────────────────────────
        if self.role == "owner":
            proj_menu = QMenu(self)
            proj_menu.addAction(t("main.edit_project"), self.edit_project)
            proj_menu.addAction(t("main.manage_access"), self.manage_access)
            proj_menu.addSeparator()
            proj_menu.addAction(t("main.archive_project"), self.archive_project_action)
            layout.addWidget(self._menu_button_icon("Project", proj_menu, "settings", C_MUTED))

        layout.addStretch()

        # Language selector
        layout.addWidget(LanguageSelector())
        layout.addSpacing(8)

        # Role badge
        role_colors = {"owner": "#FFA657", "editor": "#58A6FF", "viewer": "#848D97"}
        role_lbl = QLabel(self.role.upper())
        role_lbl.setStyleSheet(
            f"color: {role_colors.get(self.role, '#848D97')};"
            "font-size: 9pt; font-weight: bold;"
            "padding: 3px 10px; border-radius: 10px;"
            f"border: 1px solid {role_colors.get(self.role, '#848D97')};"
        )
        layout.addWidget(role_lbl)

        layout.addSpacing(12)

        # Username
        _uic = QLabel()
        _uic.setPixmap(_px("user", C_MUTED, 14))
        _uic.setStyleSheet("background: transparent;")
        layout.addWidget(_uic)
        user_lbl = QLabel(self.username)
        user_lbl.setStyleSheet("color: #E6EDF3; font-size: 10pt;")
        layout.addWidget(user_lbl)

        return bar

    def _menu_button_icon(self, label: str, menu: QMenu,
                          icon_name: str = "", icon_color: str = "#848D97") -> QToolButton:
        btn = QToolButton()
        btn.setText(f"  {label}")
        btn.setMenu(menu)
        btn.setPopupMode(QToolButton.InstantPopup)
        btn.setFixedHeight(36)
        if icon_name:
            btn.setIcon(_icon(icon_name, icon_color, 15))
            btn.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        btn.setStyleSheet("""
            QToolButton { color:#E6EDF3; background:transparent; border:none;
                          border-radius:6px; padding:0 10px; font-size:10.5pt; }
            QToolButton:hover { background-color:#21262D; }
            QToolButton:pressed { background-color:#30363D; }
            QToolButton::menu-indicator { image:none; }
        """)
        return btn

    def _menu_button(self, label: str, menu: QMenu) -> QToolButton:
        """Create a styled toolbar dropdown button."""
        btn = QToolButton()
        btn.setText(label)
        btn.setMenu(menu)
        btn.setPopupMode(QToolButton.InstantPopup)
        btn.setFixedHeight(36)
        btn.setStyleSheet("""
            QToolButton {
                color: #E6EDF3;
                background: transparent;
                border: none;
                border-radius: 6px;
                padding: 0 14px;
                font-size: 10.5pt;
            }
            QToolButton:hover {
                background-color: #21262D;
            }
            QToolButton:pressed, QToolButton[pressed=true] {
                background-color: #30363D;
            }
            QToolButton::menu-indicator { image: none; }
        """)
        return btn

    # ── Slim sidebar ──────────────────────────────────────────────────
    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setFixedWidth(200)
        sidebar.setStyleSheet(
            "background-color: #0D1117;"
            "border-right: 1px solid #21262D;"
        )
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(12)

        # Quick stats card
        stats_card = QFrame()
        stats_card.setStyleSheet(
            "background-color: #161B22;"
            "border: 1px solid #30363D;"
            "border-radius: 8px;"
        )
        stats_layout = QVBoxLayout(stats_card)
        stats_layout.setContentsMargins(12, 12, 12, 12)
        stats_layout.setSpacing(6)

        stats_title = QLabel(t("main.quick_stats_title"))
        stats_title.setStyleSheet("color: #848D97; font-size: 9pt; font-weight: bold;")
        stats_layout.addWidget(stats_title)

        self.quick_stats = QLabel()
        self.quick_stats.setStyleSheet("color: #E6EDF3; font-size: 10pt;")
        self.quick_stats.setWordWrap(True)
        stats_layout.addWidget(self.quick_stats)

        layout.addWidget(stats_card)
        layout.addStretch()

        # Back button at bottom of sidebar
        back_btn = QPushButton(t("nav.back_to_projects"))
        back_btn.setMinimumHeight(36)
        back_btn.clicked.connect(self.back_to_projects)
        layout.addWidget(back_btn)

        return sidebar

    # ── Content area ──────────────────────────────────────────────────
    def _build_content_widget(self):
        widget = QWidget()
        widget.setStyleSheet("background-color: #0D1117;")
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(20, 16, 20, 12)
        layout.setSpacing(12)

        # Header row
        header = QHBoxLayout()
        title = QLabel(t("main.test_cases_title"))
        title.setStyleSheet("font-size: 18pt; font-weight: bold; color: #E6EDF3;")
        header.addWidget(title)
        header.addStretch()

        # View mode
        view_label = QLabel(t("main.view_label"))
        view_label.setStyleSheet("color: #848D97;")
        header.addWidget(view_label)
        self.view_mode = QComboBox()
        self.view_mode.addItems([t("main.view_all"), t("main.view_mine"), t("main.view_recent")])
        self.view_mode.setMinimumHeight(34)
        self.view_mode.setMinimumWidth(160)
        self.view_mode.currentTextChanged.connect(self.change_view_mode)
        header.addWidget(self.view_mode)

        header.addSpacing(8)

        # Search
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText(t("main.search_placeholder"))
        self.search_box.setFixedWidth(260)
        self.search_box.setMinimumHeight(34)
        self.search_box.textChanged.connect(self.search_tests)
        header.addWidget(self.search_box)

        layout.addLayout(header)

        # Filter bar
        filter_bar = QFrame()
        filter_bar.setStyleSheet(
            "background-color: #161B22;"
            "border: 1px solid #21262D;"
            "border-radius: 6px;"
        )
        filter_layout = QHBoxLayout(filter_bar)
        filter_layout.setContentsMargins(12, 6, 12, 6)
        filter_layout.setSpacing(10)

        for lbl_key, attr, items in [
            ("main.filter_status",   "status_filter",   [t("common.all"), "draft", "active", "deprecated"]),
            ("main.filter_priority", "priority_filter", [t("common.all"), "low", "medium", "high", "critical"]),
            ("main.filter_tags",     "tag_filter",      [t("common.all")]),
        ]:
            lbl = QLabel(t(lbl_key))
            lbl.setStyleSheet("color: #848D97; font-size: 9.5pt;")
            filter_layout.addWidget(lbl)
            combo = QComboBox()
            combo.addItems(items)
            combo.setMinimumHeight(30)
            combo.setMinimumWidth(130)
            combo.currentTextChanged.connect(self.apply_filters)
            setattr(self, attr, combo)
            filter_layout.addWidget(combo)
            if lbl_key != "main.filter_tags":
                filter_layout.addSpacing(4)

        filter_layout.addStretch()
        clear_btn = QPushButton(t("main.clear_filters"))
        clear_btn.setMinimumHeight(30)
        clear_btn.setFixedWidth(120)
        clear_btn.clicked.connect(self.clear_filters)
        filter_layout.addWidget(clear_btn)
        layout.addWidget(filter_bar)

        # Test list
        self.test_list = QListWidget()
        self.test_list.setSpacing(3)
        self.test_list.setStyleSheet("""
            QListWidget { border: 1px solid #21262D; border-radius: 6px; }
            QListWidget::item {
                border-bottom: 1px solid #161B22;
                padding: 10px 12px;
                min-height: 44px;
            }
            QListWidget::item:selected {
                background-color: #1C2D4A;
                color: #E6EDF3;
                border-left: 3px solid #58A6FF;
            }
            QListWidget::item:hover:!selected { background-color: #161B22; }
        """)
        self.test_list.itemDoubleClicked.connect(self.view_test_details)
        self.test_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.test_list.customContextMenuRequested.connect(self.show_context_menu)
        layout.addWidget(self.test_list)

        # Footer / status bar
        footer = QHBoxLayout()
        footer.setSpacing(8)

        refresh_btn = QPushButton(t("nav.refresh"))
        refresh_btn.setMinimumHeight(34)
        refresh_btn.clicked.connect(self.reload_tests)
        footer.addWidget(refresh_btn)

        if self.role in ("owner", "editor"):
            delete_btn = QPushButton(t("main.delete_selected"))
            delete_btn.setMinimumHeight(34)
            delete_btn.clicked.connect(self.delete_test)
            footer.addWidget(delete_btn)

        footer.addStretch()

        self.status_label = QLabel(t("main.status_ready"))
        self.status_label.setStyleSheet("color: #848D97; font-size: 10pt;")
        footer.addWidget(self.status_label)

        layout.addLayout(footer)
        return widget

    # Keep old names as aliases so nothing else breaks


    def reload_tests(self):
        self.load_tags()
        self.update_status()
        self.update_quick_stats()
        self._load_tests_bg()

    def _load_tests_bg(self):
        if self._list_loader is not None:
            try:
                self._list_loader.result.disconnect()
                self._list_loader.error.disconnect()
            except Exception:
                pass
            if not hasattr(self, '_old_loaders'):
                self._old_loaders = []
            if self._list_loader.isRunning():
                self._old_loaders.append(self._list_loader)

        if hasattr(self, '_old_loaders'):
            self._old_loaders = [t for t in self._old_loaders if t.isRunning()]

        all_label = t("common.all")
        status   = None if self.status_filter.currentText()   == all_label else self.status_filter.currentText()
        priority = None if self.priority_filter.currentText() == all_label else self.priority_filter.currentText()
        tag      = None if self.tag_filter.currentText()      == all_label else self.tag_filter.currentText()
        mode     = self.view_mode.currentText()

        def fetch():
            if mode == t("main.view_mine"):
                return get_test_cases_by_user(self.project_id, self.user_id, status, priority, tag)
            elif mode == t("main.view_recent"):
                return get_recently_updated_test_cases(self.project_id, status, priority, tag)
            else:
                return get_test_cases(self.project_id, status, priority, tag)

        self.test_list.clear()
        placeholder = QListWidgetItem("Loading...")
        placeholder.setFlags(Qt.ItemIsEnabled)
        self.test_list.addItem(placeholder)

        if not hasattr(self, '_spinner_frames'):
            self._spinner_frames = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]
            self._spinner_idx = 0
            self._spinner_timer = QTimer()
            self._spinner_timer.timeout.connect(self._tick_spinner)
        self._spinner_timer.start(80)

        self._list_loader = DataLoaderThread(fetch)
        self._list_loader.result.connect(self._on_tests_loaded)
        self._list_loader.error.connect(lambda e: print(f"List load error: {e}"))
        self._list_loader.start()

    def _tick_spinner(self):
        self._spinner_idx = (self._spinner_idx + 1) % len(self._spinner_frames)
        self.status_label.setText(f"{self._spinner_frames[self._spinner_idx]} Loading...")

    def _on_tests_loaded(self, tests):
        if hasattr(self, '_spinner_timer'):
            self._spinner_timer.stop()
        self.test_list.clear()
        if not tests:
            item = QListWidgetItem(t("main.no_tests"))
            item.setFlags(Qt.ItemIsEnabled)
            self.test_list.addItem(item)
            self.update_status(0)
            return

        for test_id, title, priority, status, created, creator in tests:
            _stag = {"active":"[active]","deprecated":"[dep]"}.get(status,"")
            item = QListWidgetItem(
                f"{title}  {_stag}\n"
                f"{creator or 'Unknown'}  |  {str(created)[:10]}"
            )
            item.setIcon(_prio_icon(priority, 14))
            item.setData(Qt.UserRole, test_id)
            self.test_list.addItem(item)

        self.update_status(len(tests))

    def load_tags(self):
        current_tag = self.tag_filter.currentText()
        self.tag_filter.clear()
        self.tag_filter.addItem(t("common.all"))
        for tag in get_all_tags(self.project_id):
            self.tag_filter.addItem(tag)
        index = self.tag_filter.findText(current_tag)
        if index >= 0:
            self.tag_filter.setCurrentIndex(index)

    def apply_filters(self):
        self._load_tests_bg()

    def change_view_mode(self, mode):
        self.apply_filters()

    def search_tests(self, query):
        if not query.strip():
            self.reload_tests()
            return

        self.test_list.clear()
        results = search_test_cases(self.project_id, query)

        if not results:
            item = QListWidgetItem(t("main.no_search_results", query=query))
            item.setFlags(Qt.ItemIsEnabled)
            self.test_list.addItem(item)
            self.update_status(0, f"Search: {query}")
            return

        for test_id, title, priority, status in results:
            _stag = {"active":"[active]","deprecated":"[dep]"}.get(status,"")
            item = QListWidgetItem(f"{title}  {_stag}")
            item.setIcon(_prio_icon(priority, 14))
            item.setData(Qt.UserRole, test_id)
            self.test_list.addItem(item)

        self.update_status(len(results), f"Search: {query}")

    def clear_filters(self):
        self.status_filter.setCurrentIndex(0)
        self.priority_filter.setCurrentIndex(0)
        self.tag_filter.setCurrentIndex(0)
        self.view_mode.setCurrentIndex(0)
        self.search_box.clear()
        self.reload_tests()

    def show_context_menu(self, position):
        item = self.test_list.itemAt(position)
        if not item or not item.data(Qt.UserRole):
            return

        from PySide6.QtWidgets import QMenu
        from PySide6.QtGui import QAction

        menu = QMenu()

        view_action = QAction("View Details", self)
        view_action.triggered.connect(lambda: self.view_test_details(item))
        menu.addAction(view_action)

        if self.role in ("owner", "editor"):
            edit_action = QAction(t("test_case.edit_button"), self)
            edit_action.triggered.connect(lambda: self.edit_test_from_menu(item))
            menu.addAction(edit_action)

            duplicate_action = QAction(t("test_case.duplicate_button"), self)
            duplicate_action.triggered.connect(lambda: self.duplicate_test_from_menu(item))
            menu.addAction(duplicate_action)

            menu.addSeparator()

            delete_action = QAction(t("common.delete"), self)
            delete_action.triggered.connect(self.delete_test)
            menu.addAction(delete_action)

        menu.addSeparator()

        export_action = QAction(t("test_case.export_button"), self)
        export_action.triggered.connect(lambda: self.export_single_test(item))
        menu.addAction(export_action)

        menu.exec(self.test_list.viewport().mapToGlobal(position))

    def edit_test_from_menu(self, item):
        test_id = item.data(Qt.UserRole)
        tc = get_test_case_details(test_id)
        if tc:
            dlg = TestCaseDialog(tc[1], self.user_id, test_id, self)
            if dlg.exec() == QDialog.Accepted:
                self.reload_tests()

    def duplicate_test_from_menu(self, item):
        test_id = item.data(Qt.UserRole)
        tc = get_test_case_details(test_id)
        if tc:
            reply = QMessageBox.question(self, t("test_case.duplicate_button"),
                                         t("test_case.duplicate_confirm"),
                                         QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                create_test_case(tc[1], f"{tc[2]} (Copy)", tc[3], tc[4],
                                 tc[5], tc[6], tc[10], self.user_id)
                self.reload_tests()
                QMessageBox.information(self, t("common.success"),
                                        t("test_case.duplicate_success"))

    def export_single_test(self, item):
        test_id = item.data(Qt.UserRole)
        tc = get_test_case_details(test_id)
        if tc:
            filename, _ = QFileDialog.getSaveFileName(
                self, t("test_case.export_button"), f"{tc[2]}.txt",
                "Text Files (*.txt);;All Files (*)")
            if filename:
                try:
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(f"Test Case: {tc[2]}\n{'='*50}\n\n")
                        f.write(f"Description: {tc[3] or 'N/A'}\n\n")
                        f.write(f"Steps:\n{tc[4] or 'N/A'}\n\n")
                        f.write(f"Expected Result:\n{tc[5] or 'N/A'}\n\n")
                        f.write(f"Priority: {tc[6]}\nStatus: {tc[7]}\nTags: {tc[10] or 'None'}\n")
                    QMessageBox.information(self, t("common.success"),
                                            t("test_case.export_success"))
                except Exception as e:
                    QMessageBox.warning(self, t("common.error"),
                                        t("common.export_failed", error=str(e)))

    def add_test_case(self):
        dlg = TestCaseDialog(self.project_id, self.user_id, parent=self)
        if dlg.exec() == QDialog.Accepted:
            self.reload_tests()
            QMessageBox.information(self, t("common.success"), t("main.create_success"))

    def show_ai_generator(self):
        project = get_project_info(self.project_id)
        project_name = project[1] if project else "Unknown"
        dlg = AITestGeneratorDialog(self.project_id, project_name, self.user_id, self)
        dlg.exec()
        self.reload_tests()

    def view_test_details(self, item):
        test_id = item.data(Qt.UserRole)
        if test_id:
            dlg = TestCaseDetailsDialog(test_id, self.user_id, self.role, self)
            dlg.exec()
            self.reload_tests()

    def delete_test(self):
        item = self.test_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            QMessageBox.warning(self, t("common.no_selection"),
                                "Please select a test case to delete")
            return
        reply = QMessageBox.question(self, t("main.delete_confirm_title"),
                                     t("main.delete_confirm_msg"),
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            delete_test_case(item.data(Qt.UserRole))
            self.reload_tests()
            QMessageBox.information(self, t("common.success"), t("main.delete_success"))

    def bulk_operations(self):
        dlg = BulkOperationsDialog(self.project_id, self.user_id, self)
        if dlg.exec() == QDialog.Accepted:
            self.reload_tests()

    def import_tests(self):
        dlg = ImportDialog(self.project_id, self.user_id, self)
        if dlg.exec() == QDialog.Accepted:
            self.reload_tests()

    def export_all(self):
        tests = get_test_cases(self.project_id)
        if not tests:
            QMessageBox.warning(self, t("common.warning"), "No test cases to export")
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, t("main.export_all"),
            f"all_test_cases_{datetime.now().strftime('%Y%m%d')}.txt",
            "Text Files (*.txt);;All Files (*)")
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(f"Test Cases Export - {datetime.now()}\n{'='*80}\n\n")
                    for test in tests:
                        details = get_test_case_details(test[0])
                        if details:
                            f.write(f"Title: {details[2]}\n")
                            f.write(f"Priority: {details[6]} | Status: {details[7]}\n")
                            f.write(f"Description: {details[3] or 'N/A'}\n")
                            f.write(f"Steps: {details[4] or 'N/A'}\n")
                            f.write(f"Expected: {details[5] or 'N/A'}\n")
                            f.write(f"Tags: {details[10] or 'None'}\n{'-'*80}\n\n")
                QMessageBox.information(self, t("common.success"),
                                        f"Exported {len(tests)} test cases!")
            except Exception as e:
                QMessageBox.warning(self, t("common.error"),
                                    t("common.export_failed", error=str(e)))

    def show_statistics(self):
        StatisticsDialog(self.project_id, self).exec()

    def show_activity(self):
        ActivityLogDialog(self.project_id, self).exec()

    def show_suites(self):
        TestSuiteDialog(self.project_id, self.user_id, self).exec()

    def edit_project(self):
        project = get_project_info(self.project_id)
        if project:
            dlg = CreateProjectDialog(self)
            dlg.name.setText(project[1])
            dlg.desc.setText(project[2] or "")
            dlg.setWindowTitle(t("main.edit_project"))
            if dlg.exec() == QDialog.Accepted:
                name, desc = dlg.get_values()
                update_project(self.project_id, name, desc)
                self.setWindowTitle(t("main.window_title", project=name))
                QMessageBox.information(self, t("common.success"), t("main.project_updated"))

    def manage_access(self):
        ProjectAccessDialog(self.project_id, self).exec()

    def archive_project_action(self):
        reply = QMessageBox.question(self, t("main.archive_confirm_title"),
                                     t("main.archive_confirm_msg"),
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            archive_project(self.project_id)
            QMessageBox.information(self, t("common.success"), t("main.archive_success"))
            self.close()

    def update_status(self, count=None, extra=""):
        if count is not None:
            key = "main.status_count" if count == 1 else "main.status_count_plural"
            status_text = t(key, count=count)
            if extra:
                status_text += f" | {extra}"
            self.status_label.setText(status_text)
        else:
            self.status_label.setText(t("main.status_ready"))

    def update_quick_stats(self):
        stats = get_project_statistics(self.project_id)
        total  = stats['total']
        active = stats['by_status'].get('active', 0)
        draft  = stats['by_status'].get('draft', 0)
        passed = stats['by_result'].get('passed', 0)
        failed = stats['by_result'].get('failed', 0)

        stats_text = f"{t('main.quick_stats_title')}\n"
        stats_text += f"Total: {total}\n"
        stats_text += f"Active: {active} | Draft: {draft}\n"
        if passed > 0 or failed > 0:
            stats_text += f"Passed: {passed}  |  Failed: {failed}"
        self.quick_stats.setText(stats_text)

    def back_to_projects(self):
        reply = QMessageBox.question(self, t("main.back_confirm_title"),
                                     t("main.back_confirm_msg"),
                                     QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return

        app = QApplication.instance()

        def reopen_project(user_id, username, project_id, session_token):
            app.main_window = MainWindow(user_id, username, project_id, session_token)
            app.main_window.show()

        app.auth_window = AuthAndProjects(reopen_project)
        app.auth_window.user_id       = self.user_id
        app.auth_window.username      = self.username
        app.auth_window.session_token = self.session_token
        app.auth_window.enter_projects()
        app.auth_window.show()
        self.close()


def main():
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    load_styles(app)

    app_icon = _make_icon(_asset("logo_tcm.png"))
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)

    try:
        conn = get_connection()
        cur  = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM users")
    except Exception:
        init_db()

    def open_project(user_id, username, project_id, session_token):
        app.main_window = MainWindow(user_id, username, project_id, session_token)
        app.main_window.show()

    app.auth_window = AuthAndProjects(open_project)
    app.auth_window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()