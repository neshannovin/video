import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont
from video_studio.app import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Batch Video Studio")
    app.setOrganizationName("BatchVideoStudio")
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
