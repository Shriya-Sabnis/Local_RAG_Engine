from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QPoint, Signal, Slot, QThread, QObject
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QPushButton,
    QLineEdit,
    QTextBrowser,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
)

from app.cli.app import get_answer_service
from app.rag.answer_service import AnswerService


# ---------- Worker to call AnswerService without freezing UI ----------

class AskWorker(QObject):
    finished = Signal(dict)
    error = Signal(str)

    def __init__(self, answer_service: AnswerService, query: str, top_k: int) -> None:
        super().__init__()
        self._answer_service = answer_service
        self._query = query
        self._top_k = top_k

    @Slot()
    def run(self) -> None:
        try:
            result = self._answer_service.answer(self._query, self._top_k)
            self.finished.emit(result)
        except Exception as exc:  # noqa: BLE001
            self.error.emit(str(exc))


# ---------- AskWindow: main query + answer UI ----------

class AskWindow(QWidget):
    def __init__(self, answer_service: AnswerService, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._answer_service = answer_service

        self.setWindowTitle("Local RAG Assistant")
        self.resize(500, 400)
        self.setWindowFlags(
            Qt.Window
            | Qt.WindowStaysOnTopHint  # stays above other app windows
        )

        # Widgets
        self.query_input = QLineEdit(self)
        self.query_input.setPlaceholderText("Ask a question about your local documents...")

        self.ask_button = QPushButton("Ask", self)

        # Use QTextBrowser so we can show HTML and clickable links
        self.answer_view = QTextBrowser(self)
        self.answer_view.setStyleSheet(
            """
            QTextBrowser {
                background-color: #1e1e1e;
                color: #e0e0e0;
                font-family: Consolas, 'Courier New', monospace;
                font-size: 11pt;
            }
            """
        )
        self.answer_view.anchorClicked.connect(self._on_link_clicked)

        # Layout
        top_row = QHBoxLayout()
        top_row.addWidget(self.query_input)
        top_row.addWidget(self.ask_button)

        layout = QVBoxLayout()
        layout.addLayout(top_row)
        layout.addWidget(self.answer_view)
        self.setLayout(layout)

        # Connections
        self.ask_button.clicked.connect(self._on_ask_clicked)
        self.query_input.returnPressed.connect(self._on_ask_clicked)

    @Slot()
    def _on_ask_clicked(self) -> None:
        query = self.query_input.text().strip()
        if not query:
            return

        # UI feedback
        self.ask_button.setEnabled(False)
        self.answer_view.setHtml(
            "<p><b>Thinking...</b><br>The local RAG engine is processing your request...</p>"
        )

        try:
            # Direct, synchronous call (same as your working REPL test)
            result = self._answer_service.answer(query, top_k=4)
            self._on_answer_ready(result)
        except Exception as exc:  # noqa: BLE001
            self._on_error(str(exc))
        finally:
            self.ask_button.setEnabled(True)

    @Slot(dict)
    def _on_answer_ready(self, result: dict) -> None:
        answer_text = str(result.get("answer", "")).strip()
        matches = result.get("matches") or []

        html_parts: list[str] = []

        # Answer at the top
        if answer_text:
            safe_answer = (
                answer_text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
            )
            html_parts.append(f"<p><b>Answer:</b><br>{safe_answer}</p>")
        else:
            html_parts.append("<p><b>Answer:</b><br><i>(empty)</i></p>")

        # Sources
        if matches:
            html_parts.append("<p><b>Sources:</b></p><ul>")
            for idx, match in enumerate(matches, start=1):
                metadata = match.get("metadata") or {}
                source_path = (
                    metadata.get("source_path")
                    or metadata.get("sourcepath")
                    or metadata.get("sourceorigin")
                    or ""
                )
                chunk_index = metadata.get("chunk_index")
                if chunk_index is None:
                    chunk_index = match.get("chunk_index")

                snippet = str(match.get("document", "")).replace("\n", " ")
                if len(snippet) > 160:
                    snippet = snippet[:160] + "..."

                safe_snippet = (
                    snippet.replace("&", "&amp;")
                    .replace("<", "&lt;")
                    .replace(">", "&gt;")
                )

                if source_path:
                    file_url = Path(source_path).absolute().as_uri()
                    display_name = Path(source_path).name
                    html_parts.append(
                        f"<li>"
                        f"[{idx}] "
                        f"<a href=\"{file_url}\">{display_name}</a>"
                        f" (chunk_index={chunk_index})"
                        f"<br><code>{safe_snippet}</code>"
                        f"</li>"
                    )
                else:
                    html_parts.append(
                        f"<li>"
                        f"[{idx}] (no source path) (chunk_index={chunk_index})"
                        f"<br><code>{safe_snippet}</code>"
                        f"</li>"
                    )
            html_parts.append("</ul>")

        self.answer_view.setHtml("".join(html_parts))

    @Slot(str)
    def _on_error(self, message: str) -> None:
        safe_message = (
            message.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        self.answer_view.setHtml(
            f"<p><b>Error while answering:</b><br><code>{safe_message}</code></p>"
        )

    @Slot("QUrl")
    def _on_link_clicked(self, url) -> None:
        QDesktopServices.openUrl(url)

# ---------- FloatingIconWindow: tiny always-on-top icon ----------

class FloatingIconWindow(QWidget):
    toggle_ask = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool  # makes it more like a utility window
        )
        self.setFixedSize(40, 40)

        label = QLabel("R", self)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet(
            """
            QLabel {
                background-color: #2b2b2b;
                color: #ffffff;
                border-radius: 20px;
                font-weight: bold;
            }
            """
        )

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(label)
        self.setLayout(layout)

        self._drag_pos: Optional[QPoint] = None

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            diff = event.globalPosition().toPoint() - self._drag_pos
            self.move(self.pos() + diff)
            self._drag_pos = event.globalPosition().toPoint()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.LeftButton:
            if self._drag_pos is not None:
                self.toggle_ask.emit()
            self._drag_pos = None
        super().mouseReleaseEvent(event)


# ---------- Bootstrap: wire everything together ----------

def main() -> None:
    app = QApplication(sys.argv)

    answer_service = get_answer_service()
    ask_window = AskWindow(answer_service=answer_service)
    icon_window = FloatingIconWindow()

    def on_toggle():
        if ask_window.isVisible():
            ask_window.hide()
        else:
            icon_pos = icon_window.pos()
            ask_window.move(icon_pos.x() + 50, icon_pos.y())
            ask_window.show()
            ask_window.raise_()
            ask_window.activateWindow()

    icon_window.toggle_ask.connect(on_toggle)

    # Position icon in bottom-right by default
    screen = app.primaryScreen()
    geometry = screen.availableGeometry()
    x = geometry.right() - icon_window.width() - 20
    y = geometry.bottom() - icon_window.height() - 80
    icon_window.move(x, y)

    icon_window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()