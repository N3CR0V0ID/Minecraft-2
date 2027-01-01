
# WORLD MENU VERSION 11

import random

from js import document
from pyodide.ffi import create_proxy


UI_PATH = "game/menus/assets/ui/"


class WorldMenu:
    def __init__(self, container, on_back):
        self.container = container
        self.on_back = on_back

        self.visible = False
        self.active_tab = "worlds"

        self.tab_buttons = {}
        self.tab_panels = {}
        self.tab_click_proxies = []
        self.image_error_proxies = []

        self.add_styles()
        self.build_screen()
        self.select_tab("worlds")

    # ----------------------------------
    # STYLES
    # ----------------------------------

    def add_styles(self):
        style = document.createElement("style")
        style.textContent = """
        .world-menu-screen {
            position: absolute;
            inset: 0;
            z-index: 50;
            display: none;
            background: rgba(0, 0, 0, 0.38);
