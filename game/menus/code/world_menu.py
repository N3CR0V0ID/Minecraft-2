
# WORLD MENU VERSION 10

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
            color: white;
            font-family: "Mojangles", monospace;
        }

        /* TOP BAR */

        .world-menu-topbar {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 64px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            box-sizing: border-box;
            padding: 0 16px;

            background: #DADADA;
            border-bottom: 2px solid #252525;
            color: #303030;
        }

        .world-menu-topbar-back {
            width: 34px;
            height: 34px;
            display: flex;
            align-items: center;
            justify-content: center;

            padding: 0;
            border: none;
            background: transparent;
            cursor: pointer;
        }

        .world-menu-topbar-back:hover {
            background: rgba(0, 0, 0, 0.12);
        }

        .world-menu-topbar-back img {
            width: 19px;
            height: 19px;
            object-fit: contain;
            image-rendering: pixelated;
            filter: brightness(0) saturate(100%);
        }

        .world-menu-topbar-title {
            position: absolute;
            left: 50%;
            transform: translateX(-50%);

            margin: 0;
            color: #303030;
            font-family: "Mojangles", monospace;
            font-size: 21px;
            font-weight: normal;
            text-shadow: none;
        }

        .world-menu-topbar-right {
            width: 34px;
            height: 34px;
        }

        /* MAIN PANEL */

        .world-menu-panel {
            position: absolute;
            inset: 64px 4% 5%;
            display: flex;
            flex-direction: column;
            gap: 14px;
            box-sizing: border-box;
            padding: 14px;

            background: transparent;
            border: 2px solid #C6C6C6;
            outline: none;
        }

        /* BUTTON BASE */

        .world-menu-back,
        .world-menu-tab,
        .world-menu-action {
            box-sizing: border-box;
            border: 5px solid transparent;
            border-image-slice: 1 fill;
            border-image-width: 5px;
            border-image-repeat: stretch;
            background-color: transparent;
            background-repeat: no-repeat;
        }

        /* TABS */

        .world-menu-tabs {
            display: flex;
            justify-content: center;
            gap: 10px;
            width: 100%;
            min-height: 68px;
        }

        .world-menu-tab {
            flex: 1;
            max-width: none;
            min-width: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 12px;
            padding: 8px 12px;

            border-image-source: url(
                "game/menus/assets/ui/button_borderless_dark.png"
            );

            color: white;
            font-family: "Mojangles", monospace;
            font-size: 21px;
            cursor: pointer;
        }

        .world-menu-tab img {
            width: 32px;
            height: 32px;
            object-fit: contain;
            image-rendering: pixelated;
        }

        .world-menu-tab:hover:not(.selected) {
            filter: brightness(1.2);
        }

        .world-menu-tab:active:not(.selected) {
            filter: brightness(0.9);
        }

        .world-menu-tab.selected {
            border-image-source: url(
                "game/menus/assets/ui/button_borderless_light.png"
            );
            color: #454545;
            text-shadow: none;
        }

        .world-menu-tab.selected:hover {
            border-image-source: url(
                "game/menus/assets/ui/button_borderless_lighthover.png"
            );
        }

        .world-menu-tab.selected:active {
            border-image-source: url(
                "game/menus/assets/ui/button_borderless_lightpressed.png"
            );
            color: white;
        }

        /* CONTENT */

        .world-menu-content {
            flex: 1;
            min-height: 0;
            display: flex;
            flex-direction: column;
            background: transparent;
            border: none;
        }

        .world-menu-tab-panel {
            flex: 1;
            min-height: 0;
            display: none;
            flex-direction: column;
        }

        .world-menu-empty {
            flex: 1;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 12px;
            text-align: center;
        }

        .world-menu-empty img {
            width: 48px;
            height: 48px;
            object-fit: contain;
            image-rendering: pixelated;
            opacity: 0.85;
        }

        .world-menu-empty-title {
            color: white;
            font-size: 25px;
            text-shadow: 2px 2px 0 #222222;
        }

        .world-menu-empty-description {
            color: #BBBBBB;
            font-size: 17px;
        }

        /* FRIENDS BUTTON */

        .world-menu-friend-action {
            width: 220px;
            max-width: 220px;
            margin-top: 4px;
        }

        /* FOOTER */

        .world-menu-footer {
            display: flex;
            justify-content: flex-end;
            align-items: center;
            gap: 12px;
            min-height: 54px;
        }

        .world-menu-action {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 9px;
            width: 220px;
            max-width: 45%;
            height: 50px;
            padding: 5px 12px;

            border-image-source: url(
                "game/menus/assets/ui/button_borderless_light.png"
            );

            color: #454545;
            font-family: "Mojangles", monospace;
            font-size: 19px;
            cursor: pointer;
        }

        .world-menu-action:hover:not(:disabled) {
            border-image-source: url(
                "game/menus/assets/ui/button_borderless_lighthover.png"
            );
        }

        .world-menu-action:active:not(:disabled) {
            border-image-source: url(
                "game/menus/assets/ui/button_borderless_lightpressed.png"
            );
            color: white;
        }

        .world-menu-action:disabled {
            opacity: 0.45;
            cursor: not-allowed;
        }

        .world-menu-action img {
            width: 24px;
            height: 24px;
            object-fit: contain;
            image-rendering: pixelated;
        }

        /* MOBILE */

        @media (max-width: 600px) {
            .world-menu-topbar {
                height: 56px;
            }

            .world-menu-topbar-title {
                font-size: 18px;
            }

            .world-menu-panel {
                inset: 56px 2% 2%;
                padding: 10px;
                gap: 9px;
            }

            .world-menu-tab {
                flex-direction: column;
                gap: 3px;
                padding: 5px;
                font-size: 14px;
            }

            .world-menu-tab img {
                width: 25px;
                height: 25px;
            }

            .world-menu-empty-title {
                font-size: 19px;
            }

            .world-menu-empty-description {
                font-size: 13px;
            }
        }
        """

        document.head.appendChild(style)

    # ----------------------------------
    # IMAGE HELPER
    # ----------------------------------

    def make_image(self, filename, alt=""):
        img = document.createElement("img")
        img.src = UI_PATH + filename
        img.alt = alt
        img.draggable = False

        error_proxy = create_proxy(
            lambda event, image=img: image.remove()
        )

        img.addEventListener("error", error_proxy)
        self.image_error_proxies.append(error_proxy)

        return img

    # ----------------------------------
    # BUILD SCREEN
    # ----------------------------------

    def build_screen(self):
        self.root = document.createElement("div")
        self.root.className = "world-menu-screen"
        self.container.appendChild(self.root)

        self.build_header()

        self.panel = document.createElement("div")
        self.panel.className = "world-menu-panel"
        self.root.appendChild(self.panel)

        self.build_tabs()
        self.build_content()
        self.build_footer()

    # ----------------------------------
    # TOP BAR
    # ----------------------------------

    def build_header(self):
        self.topbar = document.createElement("div")
        self.topbar.className = "world-menu-topbar"
        self.root.appendChild(self.topbar)

        self.back_button = document.createElement("button")
        self.back_button.type = "button"
        self.back_button.className = "world-menu-topbar-back"

        self.back_button.appendChild(
            self.make_image("arrow_left_white.png", "Back")
        )

        self.back_click_proxy = create_proxy(self.handle_back)
        self.back_button.addEventListener(
            "click", self.back_click_proxy
        )

        self.topbar.appendChild(self.back_button)

        self.title = document.createElement("h1")
        self.title.className = "world-menu-topbar-title"
        self.title.textContent = "PLAY"
        self.topbar.appendChild(self.title)

        spacer = document.createElement("div")
        spacer.className = "world-menu-topbar-right"
        self.topbar.appendChild(spacer)

    # ----------------------------------
    # TABS
    # ----------------------------------

    def build_tabs(self):
        self.tabs = document.createElement("div")
        self.tabs.className = "world-menu-tabs"
        self.panel.appendChild(self.tabs)

        friends_images = [
            "friends-1.png",
            "friends-2.png",
            "friends-3.png",
        ]

        friends_icon = random.choice(friends_images)
        print("Friends tab image selected:", friends_icon)

        tab_data = [
            ("worlds", "Worlds", "worldsIcon.png"),
            ("friends", "Friends", friends_icon),
            ("servers", "Servers", "servers.png"),
        ]

        for tab_id, label, icon_file in tab_data:
            button = document.createElement("button")
            button.type = "button"
            button.className = "world-menu-tab"

            button.appendChild(
                self.make_image(icon_file, label)
            )

            text = document.createElement("span")
            text.textContent = label
            button.appendChild(text)

            proxy = create_proxy(
                lambda event, selected=tab_id:
                    self.select_tab(selected)
            )

            self.tab_click_proxies.append(proxy)
            button.addEventListener("click", proxy)

            self.tabs.appendChild(button)
            self.tab_buttons[tab_id] = button

    # ----------------------------------
    # CONTENT
    # ----------------------------------

    def build_content(self):
        self.content = document.createElement("div")
        self.content.className = "world-menu-content"
        self.panel.appendChild(self.content)

        self.worlds_panel = self.create_tab_panel(
            "worlds",
            "No worlds yet",
            "Your saved worlds will appear here.",
            "worldsIcon.png"
        )

        self.friends_panel = self.create_friends_panel()

        self.servers_panel = self.create_tab_panel(
            "servers",
            "No servers added",
            "You have not added any servers yet.",
            "servers.png"
        )

    # ----------------------------------
    # FRIENDS PANEL
    # ----------------------------------

    def create_friends_panel(self):
        panel = document.createElement("div")
        panel.className = "world-menu-tab-panel"
        self.content.appendChild(panel)

        empty = document.createElement("div")
        empty.className = "world-menu-empty"
        panel.appendChild(empty)

        heading = document.createElement("div")
        heading.className = "world-menu-empty-title"
        heading.textContent = "No friends yet!"
        empty.appendChild(heading)

        add_friend = document.createElement("button")
        add_friend.type = "button"
        add_friend.className = (
            "world-menu-action world-menu-friend-action"
        )
        add_friend.textContent = "Add Friend"
        add_friend.disabled = True
        add_friend.title = (
            "Friends support is not implemented yet."
        )

        empty.appendChild(add_friend)

        self.tab_panels["friends"] = panel
        return panel

    # ----------------------------------
    # STANDARD EMPTY TAB PANEL
    # ----------------------------------

    def create_tab_panel(self, tab_id, title, description, icon):
        panel = document.createElement("div")
        panel.className = "world-menu-tab-panel"
        self.content.appendChild(panel)

        empty = document.createElement("div")
        empty.className = "world-menu-empty"
        panel.appendChild(empty)

        empty.appendChild(self.make_image(icon, title))

        heading = document.createElement("div")
        heading.className = "world-menu-empty-title"
        heading.textContent = title
        empty.appendChild(heading)

        detail = document.createElement("div")
        detail.className = "world-menu-empty-description"
        detail.textContent = description
        empty.appendChild(detail)

        self.tab_panels[tab_id] = panel
        return panel

    # ----------------------------------
    # FOOTER
    # ----------------------------------

    def build_footer(self):
        self.footer = document.createElement("div")
        self.footer.className = "world-menu-footer"
        self.panel.appendChild(self.footer)

        self.create_button = document.createElement("button")
        self.create_button.type = "button"
        self.create_button.className = "world-menu-action"
        self.create_button.textContent = "Create New"
        self.create_button.disabled = True
        self.create_button.title = (
            "World creation is not implemented yet."
        )

        self.footer.appendChild(self.create_button)

        self.add_server_button = document.createElement("button")
        self.add_server_button.type = "button"
        self.add_server_button.className = "world-menu-action"

        self.add_server_button.appendChild(
            self.make_image("addServer.png", "Add Server")
        )

        add_text = document.createElement("span")
        add_text.textContent = "Add Server"
        self.add_server_button.appendChild(add_text)

        self.add_server_button.disabled = True
        self.add_server_button.title = (
            "Server management is not implemented yet."
        )

        self.footer.appendChild(self.add_server_button)

    # ----------------------------------
    # TAB SELECTION
    # ----------------------------------

    def select_tab(self, tab_id):
        if tab_id not in self.tab_buttons:
            return

        self.active_tab = tab_id

        for name, button in self.tab_buttons.items():
            button.className = (
                "world-menu-tab selected"
                if name == tab_id
                else "world-menu-tab"
            )

        for name, panel in self.tab_panels.items():
            panel.style.display = (
                "flex" if name == tab_id else "none"
            )

        self.create_button.style.display = (
            "flex" if tab_id == "worlds" else "none"
        )

        self.add_server_button.style.display = (
            "flex" if tab_id == "servers" else "none"
        )

    # ----------------------------------
    # SHOW / HIDE
    # ----------------------------------

    def show(self):
        self.root.style.display = "block"
        self.visible = True
        self.select_tab("worlds")

    def hide(self):
        self.root.style.display = "none"
        self.visible = False

    # ----------------------------------
    # BACK
    # ----------------------------------

    def handle_back(self, event=None):
        self.on_back()
