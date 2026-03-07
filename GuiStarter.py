import asyncio
import getpass
import os
import sys
from pprint import pprint

from PyQt6 import QtGui
from PyQt6.QtCore import QT_VERSION_STR
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QSplashScreen
from colorama import Fore
from qasync import QApplication, QEventLoop

from GUI_MainWindow import CrossStitchMain
from Resources.DMC_palette import get_DMC_palette

if __name__ == "__main__":
    # pprint(get_DMC_palette())
    debug =False
    if not debug:
        if debug:
            print(
                f"{Fore.GREEN}put this:{Fore.LIGHTBLUE_EX}\nhttps://github.com/thecodemonkey86/qt_mysql_driver/releases\n"
                f"{Fore.GREEN}and use the one for this version of QT: {QT_VERSION_STR}\n"
                f"{Fore.GREEN}the sqldrivers folder content should go in the corresponding folder, which is most likely this one\n"
                fr"{Fore.CYAN}C:\Users\{getpass.getuser()}\AppData\Local\Programs\Python\Python312\Lib\site-packages\PyQt6\Qt6\plugins\sqldrivers"
                f"{Fore.GREEN}\nor the one in your environement that looks like this\n"
                fr"{Fore.CYAN}Lib\site-packages\PyQt6\Qt6\plugins\sqldrivers"
                f"\n{Fore.GREEN}and the other 3 in a folder that is on PATH most likely this one\n"
                fr"{Fore.CYAN}C:\Users\{getpass.getuser()}\AppData\Local\Programs\Python\Python312"
                f"{Fore.MAGENTA}\nmake sure this last path is on the windows PATH\n"
                f"{Fore.LIGHTBLUE_EX}https://www.architectryan.com/2018/03/17/add-to-the-path-on-windows-10/\n"
                f"{Fore.GREEN}you will probably have to to this too\n"
                f"{Fore.YELLOW}python -m spacy download en_core_web_sm{Fore.RESET}")

        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = r"Resources/redditscrapper-DukeArchibald.json"

        # create event loop
        app = QApplication(sys.argv)
        pixmap = QtGui.QPixmap('Resources/Icon.png')
        splash = QSplashScreen(pixmap)
        splash.show()
        loop = QEventLoop(app)
        asyncio.set_event_loop(loop)

        # make all the app darkmode and add icon for all the app
        # dark_stylesheet = qdarkstyle.load_stylesheet_pyqt6()
        # app.setStyleSheet(dark_stylesheet + "QMessageBox { messagebox-text-interaction-flags: 5; }")
        app.setWindowIcon(QIcon('Resources/Icon.png'))

        # make main windows and threads
        print("start")
        with loop:

            main = CrossStitchMain(app)
            main.show()

            splash.finish(main)
            loop.run_forever()
        if debug:
            input("pause press enter to close")
