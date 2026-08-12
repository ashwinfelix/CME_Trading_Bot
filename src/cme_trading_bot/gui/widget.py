"""The floating avatar + chat-bubble widget."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from .. import config
from .worker import RefreshResult

BIAS_COLORS = {
    "STRONG BUY": "#16c784",
    "BUY": "#4caf50",
    "NEUTRAL": "#9e9e9e",
    "SELL": "#ef5350",
    "STRONG SELL": "#d32f2f",
}
BIAS_ARROWS = {
    "STRONG BUY": "▲▲",
    "BUY": "▲",
    "NEUTRAL": "–",
    "SELL": "▼",
    "STRONG SELL": "▼▼",
}


class AvatarButton(QPushButton):
    """A draggable circular button: click toggles the bubble, drag moves the window.

    Movement is tracked as incremental deltas between consecutive mouse-move events
    (not an absolute offset from the press point) so a single stray move event can't
    make the window jump - each step only ever nudges it by that step's delta.
    """

    DRAG_THRESHOLD = 6

    def __init__(self) -> None:
        super().__init__()
        self._last_pos = None
        self._moved_total = 0
        self._dragged = False

    def mousePressEvent(self, e) -> None:  # noqa: N802 - Qt override
        if e.button() == Qt.LeftButton:
            self._last_pos = e.globalPosition().toPoint()
            self._moved_total = 0
            self._dragged = False
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e) -> None:  # noqa: N802 - Qt override
        if self._last_pos is not None and (e.buttons() & Qt.LeftButton):
            current = e.globalPosition().toPoint()
            delta = current - self._last_pos
            self._last_pos = current
            self._moved_total += delta.manhattanLength()
            if not self._dragged and self._moved_total > self.DRAG_THRESHOLD:
                self._dragged = True
                self.blockSignals(True)
            if self._dragged:
                self.window().move(self.window().pos() + delta)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802 - Qt override
        super().mouseReleaseEvent(e)
        if self._dragged:
            self.blockSignals(False)
        self._last_pos = None
        self._moved_total = 0
        self._dragged = False


class BotWidget(QWidget):
    symbolChanged = Signal(str)
    balanceChanged = Signal(float)
    riskPctChanged = Signal(float)
    quitRequested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._build_ui()
        self.move(80, 80)

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(6)
        outer.setAlignment(Qt.AlignTop | Qt.AlignLeft)

        avatar_row = QHBoxLayout()
        self.avatar = AvatarButton()
        self.avatar.setFixedSize(64, 64)
        self.avatar.setCursor(Qt.PointingHandCursor)
        self.avatar.clicked.connect(self.toggle_bubble)
        self._set_avatar_color("#9e9e9e", "…")
        avatar_row.addWidget(self.avatar)
        avatar_row.addStretch()
        outer.addLayout(avatar_row)

        self.bubble = QFrame()
        self.bubble.setObjectName("bubble")
        self.bubble.setFixedWidth(380)
        self.bubble.setStyleSheet(
            """
            QFrame#bubble { background-color: rgba(28, 28, 32, 235); border-radius: 16px; }
            QLabel { color: #eeeeee; }
            QComboBox, QDoubleSpinBox {
                background-color: #3a3a40; color: #eee; border-radius: 6px;
                padding: 3px 6px; border: 1px solid #555;
            }
            QPushButton#quitBtn {
                background-color: #444; color: #eee; border-radius: 6px; padding: 4px 10px;
            }
            QPushButton#quitBtn:hover { background-color: #d32f2f; }
            """
        )
        bubble_layout = QVBoxLayout(self.bubble)
        bubble_layout.setContentsMargins(14, 14, 14, 14)
        bubble_layout.setSpacing(8)

        controls = QHBoxLayout()
        self.symbol_combo = QComboBox()
        self.symbol_combo.addItems(sorted(config.CONTRACTS.keys()))
        self.symbol_combo.setCurrentText(config.DEFAULT_SYMBOL)
        self.symbol_combo.currentTextChanged.connect(self.symbolChanged.emit)
        controls.addWidget(self.symbol_combo)

        self.balance_spin = QDoubleSpinBox()
        self.balance_spin.setRange(0, 10_000_000)
        self.balance_spin.setPrefix("$")
        self.balance_spin.setDecimals(0)
        self.balance_spin.setValue(25000)
        self.balance_spin.setSingleStep(500)
        self.balance_spin.valueChanged.connect(self.balanceChanged.emit)
        controls.addWidget(self.balance_spin)

        self.risk_spin = QDoubleSpinBox()
        self.risk_spin.setRange(0.1, 10.0)
        self.risk_spin.setSuffix("% risk")
        self.risk_spin.setValue(1.0)
        self.risk_spin.setSingleStep(0.25)
        self.risk_spin.valueChanged.connect(self.riskPctChanged.emit)
        controls.addWidget(self.risk_spin)
        bubble_layout.addLayout(controls)

        self.status_label = QLabel("Loading…")
        self.status_label.setWordWrap(True)
        bubble_layout.addWidget(self.status_label)

        self.body = QTextBrowser()
        self.body.setOpenExternalLinks(False)
        self.body.setStyleSheet("background: transparent; border: none; color: #eee;")
        self.body.setMinimumHeight(380)
        self.body.setMaximumHeight(520)
        bubble_layout.addWidget(self.body)

        footer_row = QHBoxLayout()
        footer_row.addStretch()
        quit_btn = QPushButton("Quit")
        quit_btn.setObjectName("quitBtn")
        quit_btn.clicked.connect(self.quitRequested.emit)
        footer_row.addWidget(quit_btn)
        bubble_layout.addLayout(footer_row)

        outer.addWidget(self.bubble)
        self.bubble.setVisible(False)

    def toggle_bubble(self) -> None:
        self.bubble.setVisible(not self.bubble.isVisible())
        self.adjustSize()

    def _set_avatar_color(self, hex_color: str, text: str) -> None:
        self.avatar.setText(text)
        self.avatar.setStyleSheet(
            f"""
            QPushButton {{
                background-color: {hex_color};
                border-radius: 32px;
                border: 3px solid white;
                color: white;
                font-weight: bold;
                font-size: 18px;
            }}
            """
        )

    def show_refreshing(self) -> None:
        self.status_label.setText("Refreshing…")

    def show_error(self, message: str) -> None:
        self._set_avatar_color("#9e9e9e", "!")
        self.status_label.setText(f"⚠ {message}")

    def show_result(self, result: RefreshResult) -> None:
        color = BIAS_COLORS.get(result.ensemble.bias, "#9e9e9e")
        arrow = BIAS_ARROWS.get(result.ensemble.bias, "–")
        self._set_avatar_color(color, arrow)
        self.status_label.setText(f"{result.spec.name} ({result.symbol}) · live")
        self.body.setHtml(self._render_html(result))

    def _render_html(self, result: RefreshResult) -> str:
        color = BIAS_COLORS.get(result.ensemble.bias, "#9e9e9e")
        parts: list[str] = []

        if result.snapshot:
            s = result.snapshot
            chg_color = "#4caf50" if s.change >= 0 else "#ef5350"
            parts.append(
                f"<h2 style='margin:0'>{result.spec.name} <span style='color:#999;font-size:13px'>({result.symbol})</span></h2>"
                f"<p style='font-size:20px;margin:2px 0'>{s.last_price:,.2f} "
                f"<span style='color:{chg_color};font-size:14px'>{s.change:+,.2f} ({s.change_pct:+.2f}%)</span></p>"
            )

        parts.append(
            f"<p style='font-size:17px;margin:6px 0'><b style='color:{color}'>{result.ensemble.bias}</b> "
            f"<span style='color:#999'>(score {result.ensemble.score:+.2f})</span></p>"
        )

        if result.trade_plan:
            tp = result.trade_plan
            dir_color = "#4caf50" if tp.direction == "BUY" else "#ef5350"
            parts.append(
                "<div style='background:#232327;border-radius:8px;padding:8px;margin:6px 0'>"
                f"<b style='color:{dir_color}'>{tp.direction} plan</b> "
                f"<span style='color:#999'>(ATR {tp.atr:.2f})</span><br>"
                f"Entry: <b>{tp.entry:,.2f}</b> &nbsp; "
                f"Stop: <b style='color:#ef5350'>{tp.stop:,.2f}</b> &nbsp; "
                f"Target: <b style='color:#4caf50'>{tp.target:,.2f}</b><br>"
                f"Size: <b>{tp.contracts}</b> contract(s) &nbsp; "
                f"Risk: ${tp.dollar_risk:,.0f} &nbsp; Reward: ${tp.dollar_reward:,.0f}<br>"
                f"Approx. margin used: ${tp.margin_used:,.0f} / available after: ${tp.margin_available:,.0f}"
                + (f"<br><i style='color:#e0a020'>{tp.note}</i>" if tp.note else "")
                + "</div>"
            )
        else:
            parts.append(
                "<p style='color:#999;font-style:italic'>No clear directional edge right now - "
                "no trade plan suggested.</p>"
            )

        parts.append("<p style='margin:10px 0 4px;color:#aaa'><b>Strategy breakdown</b></p>")
        parts.append("<table width='100%' cellspacing='0' cellpadding='3' style='font-size:12px'>")
        for r in result.ensemble.results:
            sig_color = {"BUY": "#4caf50", "SELL": "#ef5350", "HOLD": "#888"}[r.signal]
            parts.append(
                "<tr>"
                f"<td>{r.name}</td>"
                f"<td style='color:#777'>{r.timeframe}</td>"
                f"<td style='color:{sig_color};text-align:center'><b>{r.signal}</b></td>"
                f"<td style='color:#999;text-align:right'>{r.confidence:.0%}</td>"
                "</tr>"
                f"<tr><td colspan='4' style='color:#666;font-size:11px;padding-bottom:4px'>{r.reason}</td></tr>"
            )
        parts.append("</table>")

        if result.headlines:
            parts.append("<p style='margin:10px 0 4px;color:#aaa'><b>News</b></p><ul style='margin:0;padding-left:18px'>")
            for h in result.headlines[:6]:
                parts.append(f"<li style='margin-bottom:4px'>{h.title} <span style='color:#666'>({h.source})</span></li>")
            parts.append("</ul>")

        parts.append(
            "<p style='margin-top:10px;color:#666;font-size:10px'>Analysis only - approximate margins, "
            "delayed free data, not a broker connection. Verify prices/margin in your CQG simulator "
            "before placing any trade.</p>"
        )
        return "".join(parts)
