"""Keep application windows reachable in Qt logical pixels (DPI-aware)."""
import logging
import weakref

from PyQt6.QtCore import QObject, QEvent, QTimer, QRect, Qt
from PyQt6.QtGui import QGuiApplication, QCursor
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QWidget, QDialog, QFrame, QMainWindow,
    QWizard, QMessageBox, QScrollArea, QVBoxLayout, QLayout, QFormLayout,
    QLabel, QTableView, QTreeView,
)

log = logging.getLogger(__name__)


def bounded_geometry(rect, available, margin=12):
    margin = min(margin, max(0, min(available.width(), available.height()) // 10))
    area = available.adjusted(margin, margin, -margin, -margin)
    width = min(max(1, rect.width()), max(1, area.width()))
    height = min(max(1, rect.height()), max(1, area.height()))
    x = max(area.left(), min(rect.x(), area.right() - width + 1))
    y = max(area.top(), min(rect.y(), area.bottom() - height + 1))
    return QRect(x, y, width, height)


def _is_button_row(item):
    """True om layoutposten är en knapprad som ska stanna kvar längst ned."""
    layout = item.layout()
    if layout is None:
        return False
    from PyQt6.QtWidgets import QDialogButtonBox

    buttons = 0
    for index in range(layout.count()):
        child = layout.itemAt(index)
        if child is None:
            continue
        widget = child.widget()
        if isinstance(widget, QDialogButtonBox):
            return True
        if widget is not None and widget.__class__.__name__.endswith("QPushButton"):
            buttons += 1
    return buttons > 0


def _scroll_layout(widget):
    """Gör innehållet skrollbart när fönstret inte får plats på skärmen.

    Viktigt: en knapprad längst ned (Spara/Avbryt, OK) **pinnas** kvar utanför
    skrollområdet. Annars hamnar de viktigaste knapparna under skrollen på en
    liten skärm – precis det man vill undvika när fönstret är trångt.
    """
    old = widget.layout()
    if old is None or getattr(widget, '_screen_scroll', None) is not None:
        return
    # Existing scrolling dialogs retain their carefully positioned footers.
    if any(old.indexOf(scroll) >= 0 for scroll in widget.findChildren(QScrollArea)):
        return
    natural = old.minimumSize()
    content = QWidget()
    content.setMinimumSize(natural)
    pinned = []
    while old.count():
        item = old.takeAt(old.count() - 1)
        if item is None:
            continue
        if _is_button_row(item):
            pinned.insert(0, item)
        else:
            _append_item_to(content, item)
    # Sätt tillbaka fästa rader i botten av det skrollbara innehållet är fel –
    # de ska ligga utanför skrollen. Egna layouts läggs i content ovan.
    scroll = QScrollArea(widget)
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setWidget(content)
    root = QVBoxLayout(widget)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)
    root.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
    root.addWidget(scroll, stretch=1)
    for item in pinned:
        _place_item_in_layout(root, item)
    widget._screen_scroll = scroll


def _append_item_to(container, item):
    """Lägg en layoutpost i containerns layout (skapar den vid behov)."""
    layout = container.layout()
    if layout is None:
        layout = QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
    _place_item_in_layout(layout, item)


def _place_item_in_layout(layout, item):
    widget = item.widget()
    if widget is not None:
        layout.addWidget(widget)
        return
    child_layout = item.layout()
    if child_layout is not None:
        layout.addLayout(child_layout)
        return
    if item.spacerItem() is not None:
        layout.addItem(item)


def fit_dialog_to_screen(window, fraction=0.94, min_width=760, min_height=520):
    """Verktyg: låt en dialog fylla skärmen i stället för att kräva scrollande.

    Används av dialoger som annars öppnas i en fast storlek (t.ex. adressboken)
    och därmed hamnar utanför skärmen på små/HiDPI-skärmar. Sätter en minsta
    storlek som ryms, maximerar höjden och centrerar på den skärm muspekaren
    står på.
    """
    if window is None:
        return None
    try:
        screen = (
            QGuiApplication.screenAt(QCursor.pos())
            or window.screen()
            or QGuiApplication.primaryScreen()
        )
    except RuntimeError:
        return None
    if screen is None:
        return None
    area = screen.availableGeometry()
    bounds = area.adjusted(12, 12, -12, -12)
    frame = window.frameGeometry()
    frame_w = max(0, frame.width() - window.width())
    frame_h = max(0, frame.height() - window.height())
    width = min(max(min_width, int(area.width() * fraction)), max(1, bounds.width() - frame_w))
    height = min(max(min_height, int(area.height() * fraction)), max(1, bounds.height() - frame_h))
    width = max(1, width)
    height = max(1, height)
    window.setMinimumSize(min(min_width, width), min(min_height, height))
    window.resize(width, height)
    target = bounded_geometry(
        QRect(
            area.x() + max(0, (area.width() - (width + frame_w)) // 2),
            area.y() + max(0, (area.height() - (height + frame_h)) // 2),
            width,
            height,
        ),
        area,
    )
    window.move(target.topLeft())
    return width, height


def adapt_form_rows(window):
    """Labels go above fields when necessary instead of forcing window width."""
    for form in window.findChildren(QFormLayout):
        if form.property("mailofferAdaptive"):
            continue
        form.setProperty("mailofferAdaptive", True)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        for row in range(form.rowCount()):
            item = form.itemAt(row, QFormLayout.ItemRole.LabelRole)
            if item is not None and isinstance(item.widget(), QLabel):
                item.widget().setWordWrap(True)


def adapt_tables(window):
    """Bound auto-measure work, enable column reorder/sort indicators, recalculate metrics on DPI/font changes."""
    for table in window.findChildren(QTableView):
        if not table.property('mailofferReadableTable'):
            table.setProperty('mailofferReadableTable', True)
            table.setAlternatingRowColors(True)
            table.setWordWrap(False)
            table.setTextElideMode(Qt.TextElideMode.ElideRight)
            table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
            table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
            header = table.horizontalHeader()
            header.setResizeContentsPrecision(200)
            if header.count() > 1:
                header.setSectionsMovable(True)
                header.setSectionsClickable(True)
                header.setSortIndicatorShown(True)
        fm = table.fontMetrics()
        font_h = fm.height()
        if table.property('mailofferFontHeight') != font_h:
            table.setProperty('mailofferFontHeight', font_h)
            header = table.horizontalHeader()
            header.setMinimumSectionSize(max(72, fm.horizontalAdvance('MMMMMM')))
            rows = table.verticalHeader()
            rows.setMinimumSectionSize(28)
            rows.setDefaultSectionSize(max(32, font_h + 14))


def adapt_trees(window):
    """Uniform row heights, movable/clickable multi-column headers and smooth HiDPI scrolling."""
    for tree in window.findChildren(QTreeView):
        if not tree.property('mailofferReadableTree'):
            tree.setProperty('mailofferReadableTree', True)
            tree.setAlternatingRowColors(True)
            tree.setUniformRowHeights(True)
            tree.setWordWrap(False)
            tree.setTextElideMode(Qt.TextElideMode.ElideRight)
            tree.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
            tree.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
            header = tree.header()
            header.setResizeContentsPrecision(200)
            if header.count() > 1:
                header.setSectionsMovable(True)
                header.setSectionsClickable(True)
                header.setSortIndicatorShown(True)
        fm = tree.fontMetrics()
        font_h = fm.height()
        if tree.property('mailofferTreeFontHeight') != font_h:
            tree.setProperty('mailofferTreeFontHeight', font_h)
            tree.header().setMinimumSectionSize(max(72, fm.horizontalAdvance('MMMMMM')))


def adapt_combos(window):
    """Prevent long dropdown entries from forcing window overflow on compact screens."""
    for combo in window.findChildren(QComboBox):
        if combo.property('mailofferAdaptiveCombo'):
            continue
        combo.setProperty('mailofferAdaptiveCombo', True)
        if combo.sizeAdjustPolicy() == QComboBox.SizeAdjustPolicy.AdjustToContentsOnFirstShow:
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            if combo.minimumContentsLength() <= 0:
                combo.setMinimumContentsLength(12)
        view = combo.view()
        if view is not None:
            view.setTextElideMode(Qt.TextElideMode.ElideNone)


def _content_hint(window):
    """(bredd, höjd) som fönstrets innehåll vill ha – utan att gå över skärmen."""
    layout = window.layout()
    if layout is None:
        return None
    try:
        hint = layout.totalSizeHint()
    except Exception:
        return None
    if hint.width() <= 0 or hint.height() <= 0:
        return None
    return hint


def fit_window(window, available=None):
    """Anpassa ett fönster till skärmen – litet nog att rymmas, stort nog att läsas.

    Körs automatiskt för varje dialog som visas (se ``install_screen_fit``)
    samt manuellt av dialoger som redan satt sin egen storlek.

    Regler:
    * Fönstret får aldrig vara större än skärmens tillgängliga yta.
    * Ett fönster som är mindre än sitt innehåll krymps inte ihop – det får
      en skrollbar yta i stället, så att ingen kontroll blir onåbar.
    * En dialog som *vill* vara mindre än skärmen behåller sin storlek
      (den ska inte tvingas fylla skärmen).
    """
    if not isinstance(window, (QDialog, QMainWindow)) or not window.isWindow():
        return
    refresh_dpi = getattr(window, '_refresh_dpi_assets', None)
    if callable(refresh_dpi):
        try:
            refresh_dpi()
        except Exception:
            log.debug("undantag ignorerat", exc_info=True)
    adapt_form_rows(window)
    adapt_tables(window)
    adapt_trees(window)
    adapt_combos(window)
    if window.isMinimized() or window.isMaximized() or window.isFullScreen():
        return
    if available is None:
        screen = QGuiApplication.screenAt(window.frameGeometry().center())
        if screen is None and window.parentWidget() is not None:
            screen = window.parentWidget().screen()
        screen = screen or QGuiApplication.screenAt(QCursor.pos()) or window.screen()
        if screen is None:
            return
        available = screen.availableGeometry()
    frame = window.frameGeometry()
    dx = max(0, frame.width() - window.width())
    dy = max(0, frame.height() - window.height())
    bounds = available.adjusted(12, 12, -12, -12)
    limit_width = max(1, bounds.width() - dx)
    limit_height = max(1, bounds.height() - dy)
    hint = _content_hint(window)
    oversized = (window.minimumWidth() > limit_width or window.minimumHeight() > limit_height
                 or window.minimumSizeHint().width() > limit_width
                 or window.minimumSizeHint().height() > limit_height
                 or (hint is not None and hint.height() > limit_height))
    if oversized:
        if isinstance(window, QWizard):
            for page_id in window.pageIds():
                _scroll_layout(window.page(page_id))
        elif isinstance(window, QMainWindow):
            if not getattr(window, '_screen_central_scroll', None):
                content = window.takeCentralWidget()
                if content is not None:
                    scroll = QScrollArea()
                    scroll.setWidgetResizable(True)
                    scroll.setWidget(content)
                    window.setCentralWidget(scroll)
                    window._screen_central_scroll = scroll
        elif not isinstance(window, QMessageBox):
            _scroll_layout(window)
        layout = window.layout()
        if layout is not None and not isinstance(window, QMainWindow):
            layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
    window.setMinimumSize(min(window.minimumWidth(), limit_width), min(window.minimumHeight(), limit_height))
    # Respect smaller/fixed preferred sizes; never enlarge windows automatically.
    window.resize(min(window.width(), limit_width), min(window.height(), limit_height))
    target = bounded_geometry(window.frameGeometry(), available)
    window.move(target.topLeft())


class ScreenFitController(QObject):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self._pending = {}
        app.installEventFilter(self)
        app.screenAdded.connect(self._screen_added)
        app.screenRemoved.connect(lambda screen: self.refit_all())
        for screen in app.screens():
            self._screen_added(screen)

    def _cleanup_pending(self, wid):
        timer = self._pending.pop(wid, None)
        if timer is not None:
            try:
                timer.stop()
                timer.deleteLater()
            except RuntimeError:
                log.debug("undantag ignorerat", exc_info=True)

    def _connect_window_screen(self, window):
        try:
            handle = window.windowHandle()
            if handle is not None and not getattr(window, '_screen_fit_connected', False):
                ref = weakref.ref(window)
                handle.screenChanged.connect(
                    lambda _screen, r=ref: self.schedule(r()) if r() is not None and r().isVisible() else None
                )
                window._screen_fit_connected = True
        except RuntimeError:
            log.debug("undantag ignorerat", exc_info=True)

    def _screen_added(self, screen):
        screen.availableGeometryChanged.connect(lambda rect: self.refit_all())
        screen.logicalDotsPerInchChanged.connect(lambda dpi: self.refit_all())
        if hasattr(screen, 'physicalDotsPerInchChanged'):
            screen.physicalDotsPerInchChanged.connect(lambda dpi: self.refit_all())
        self.refit_all()

    def refit_all(self):
        for widget in self.app.topLevelWidgets():
            if widget.isVisible():
                self.schedule(widget)

    def schedule(self, window):
        if window is None or not isinstance(window, (QDialog, QMainWindow)):
            return
        try:
            if not window.isWindow() or not window.isVisible():
                return
        except RuntimeError:
            return
        wid = id(window)
        existing = self._pending.get(wid)
        if existing is not None:
            try:
                existing.start(60)
                return
            except RuntimeError:
                self._pending.pop(wid, None)
        try:
            reference = weakref.ref(window, lambda _r, key=wid: self._cleanup_pending(key))
        except TypeError:
            return
        timer = QTimer(self)
        timer.setSingleShot(True)
        self._pending[wid] = timer

        def run():
            self._pending.pop(wid, None)
            try:
                timer.deleteLater()
            except RuntimeError:
                log.debug("undantag ignorerat", exc_info=True)
            target = reference()
            if target is None:
                return
            try:
                if not target.isVisible():
                    return
                fit_window(target)
                self._connect_window_screen(target)
            except RuntimeError:
                log.debug("undantag ignorerat", exc_info=True)

        timer.timeout.connect(run)
        timer.start(60)

    def eventFilter(self, watched, event):
        if event is None or not isinstance(watched, (QDialog, QMainWindow)):
            return False
        etype = event.type()
        if etype == QEvent.Type.Show:
            try:
                if watched.isWindow():
                    self._connect_window_screen(watched)
                    self.schedule(watched)
            except RuntimeError:
                log.debug("undantag ignorerat", exc_info=True)
        elif etype in (
            QEvent.Type.Resize,
            QEvent.Type.FontChange,
            QEvent.Type.StyleChange,
        ):
            try:
                if watched.isVisible() and watched.isWindow():
                    self.schedule(watched)
            except RuntimeError:
                log.debug("undantag ignorerat", exc_info=True)
        return False


def install_screen_fit(app):
    controller = getattr(app, '_mailoffer_screen_fit', None)
    if controller is None:
        controller = ScreenFitController(app)
        app._mailoffer_screen_fit = controller
    return controller
