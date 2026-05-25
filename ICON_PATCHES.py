"""
ICON INTEGRATION PATCH GUIDE
==============================
1. Run:  python download_icons.py
2. Drop  icons.py  next to  app.py
3. Apply the patches below (search → replace in app.py)

Add this import near the top of app.py (after existing imports):
───────────────────────────────────────────────────────────────
    from icons import icon, px, priority_icon, status_icon, result_icon, role_icon
    from icons import C_BLUE, C_GREEN, C_RED, C_ORANGE, C_MUTED, C_GOLD

═══════════════════════════════════════════════════════════════
PATCH 1 — Toolbar menu buttons  (_build_toolbar)
═══════════════════════════════════════════════════════════════

BEFORE:
    layout.addWidget(self._menu_button("📁  " + "File", file_menu))

AFTER:
    file_btn = self._menu_button("  File", file_menu)
    file_btn.setIcon(icon("folder", C_BLUE, 16))
    file_btn.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    layout.addWidget(file_btn)

─── repeat pattern for the other three menus: ───────────────

    # Actions  →  icon("zap",        C_ORANGE, 16)
    # View     →  icon("bar-chart-2", C_BLUE,   16)
    # Project  →  icon("settings",   C_MUTED,  16)

═══════════════════════════════════════════════════════════════
PATCH 2 — Test list items  (_on_tests_loaded)
══════════════════════════════════════════════════════════════
Replace emoji strings in the item label with plain text;
render the icon via a custom QStyledItemDelegate (see below).
Or use the simpler Unicode bullet approach:

BEFORE:
    priority_icon = {"low":"🟢","medium":"🟡","high":"🟠","critical":"🔴"}.get(priority,"·")
    status_icon   = {"active":"✅","deprecated":"❌"}.get(status,"·")
    item = QListWidgetItem(
        f"{priority_icon} {status_icon} {title}\n"
        f"{creator or 'Unknown'}  ·  {str(created)[:10]}"
    )
    item.setData(Qt.UserRole, test_id)

AFTER:
    item = QListWidgetItem(
        f"  {title}\n  {creator or 'Unknown'}  ·  {str(created)[:10]}"
    )
    item.setData(Qt.UserRole, test_id)
    item.setData(Qt.UserRole + 1, priority)   # store for delegate
    item.setData(Qt.UserRole + 2, status)
    item.setIcon(priority_icon(priority, 14))  # QListWidget shows icon left of text

═══════════════════════════════════════════════════════════════
PATCH 3 — Sidebar Back button
═══════════════════════════════════════════════════════════════

BEFORE:
    back_btn = QPushButton(t("nav.back_to_projects"))

AFTER:
    back_btn = QPushButton(t("nav.back_to_projects"))
    back_btn.setIcon(icon("arrow-left", C_MUTED, 14))

═══════════════════════════════════════════════════════════════
PATCH 4 — Refresh / Delete / action buttons in footer
═══════════════════════════════════════════════════════════════

    refresh_btn.setIcon(icon("refresh-cw",  C_MUTED, 14))
    delete_btn.setIcon (icon("trash-2",     C_RED,   14))

═══════════════════════════════════════════════════════════════
PATCH 5 — Dialog title icons  (TestCaseDialog, etc.)
═══════════════════════════════════════════════════════════════

    # Add next to the title QLabel in any dialog:
    title_icon = QLabel()
    title_icon.setPixmap(px("file-text", C_BLUE, 22))
    title_icon.setStyleSheet("background: transparent;")
    header_row = QHBoxLayout()
    header_row.addWidget(title_icon)
    header_row.addWidget(title_label)
    header_row.addStretch()
    layout.addLayout(header_row)   # replaces layout.addWidget(title_label)

═══════════════════════════════════════════════════════════════
PATCH 6 — Execute dialog result icons
═══════════════════════════════════════════════════════════════

In  filter_executions():

BEFORE:
    result_icon = {"passed": "✅", "failed": "❌",
                   "blocked": "⛔", "skipped": "⏭️"}.get(ex[3], "?")
    ...
    self.exec_list.addItem(f"{result_icon} {ex[3].upper()} ...")

AFTER:
    item = QListWidgetItem(f"  {ex[3].upper()} by {ex[6]} ...")
    item.setIcon(result_icon(ex[3], 16))
    self.exec_list.addItem(item)

═══════════════════════════════════════════════════════════════
PATCH 7 — Language selector globe
═══════════════════════════════════════════════════════════════

BEFORE:
    lbl = QLabel("🌐")
    lbl.setStyleSheet("color: #848D97; font-size: 14px;")

AFTER:
    lbl = QLabel()
    lbl.setPixmap(px("globe", C_MUTED, 16))
    lbl.setStyleSheet("background: transparent;")

═══════════════════════════════════════════════════════════════
PATCH 8 — TestCaseDetailsDialog tab icons
═══════════════════════════════════════════════════════════════

    tabs.addTab(self.details_tab(),    t("test_case.tab_details"))
    tabs.addTab(self.executions_tab(), t("test_case.tab_executions"))
    tabs.addTab(self.comments_tab(),   t("test_case.tab_comments"))
    tabs.addTab(self.attachments_tab(),t("test_case.tab_attachments"))

    tabs.setTabIcon(0, icon("file-text",      C_BLUE,   14))
    tabs.setTabIcon(1, icon("play",           C_GREEN,  14))
    tabs.setTabIcon(2, icon("message-square", C_MUTED,  14))
    tabs.setTabIcon(3, icon("paperclip",      C_MUTED,  14))

═══════════════════════════════════════════════════════════════
PATCH 9 — Add / Edit / Save buttons across all dialogs
═══════════════════════════════════════════════════════════════

    save_btn.setIcon  (icon("save",       C_DEFAULT, 14))
    cancel_btn.setIcon(icon("x",          C_MUTED,   14))
    back_btn.setIcon  (icon("arrow-left", C_MUTED,   14))
    edit_btn.setIcon  (icon("pencil",     C_BLUE,    14))

═══════════════════════════════════════════════════════════════
PATCH 10 — AI Generator button
═══════════════════════════════════════════════════════════════

    self.generate_btn.setIcon(icon("wand-2", "#E6EDF3", 16))

═══════════════════════════════════════════════════════════════
PYINSTALLER — bundle the icons/ folder
═══════════════════════════════════════════════════════════════

In TestCaseManager.spec, change:

    datas = [('styles.qss', '.')]

to:

    datas = [('styles.qss', '.'), ('icons', 'icons')]

═══════════════════════════════════════════════════════════════
COMPLETE ICON MAP  (emoji → Lucide name)
═══════════════════════════════════════════════════════════════

Emoji     →  Lucide name          Colour
─────────────────────────────────────────────────────────────
📁        →  folder               C_BLUE
⚡        →  zap                  C_ORANGE
📊        →  bar-chart-2          C_BLUE
⚙️        →  settings             C_MUTED
📎        →  paperclip            C_MUTED
⚠️        →  alert-triangle       C_ORANGE
✅        →  check-circle-2       C_GREEN
❌        →  x-circle             C_RED
⛔        →  ban                  C_ORANGE
⏭️        →  skip-forward         C_MUTED
👤        →  user                 C_MUTED
👑        →  crown                C_GOLD
✏️        →  pencil               C_BLUE
👁        →  eye                  C_MUTED
🟢        →  circle (filled)      C_GREEN
🟡        →  circle (filled)      C_ORANGE
🟠        →  circle (filled)      C_RED
🔴        →  circle (filled)      C_CRITICAL
🌐        →  globe                C_MUTED
💬        →  message-square       C_MUTED
✨        →  wand-2               C_BLUE
"""
