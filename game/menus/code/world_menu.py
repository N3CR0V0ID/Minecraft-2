# WORLD MENU VERSION 16
# Uses a solid contrasting hover colour for popup buttons; preserves numeric-only seeds.

import json
import random

from js import document, window
from pyodide.ffi import create_proxy


UI_PATH = "game/menus/assets/ui/"
WORLD_STORAGE_KEY = "minecraft2_saved_worlds"


class WorldMenu:
    def __init__(self, container, on_back, on_play=None):
        self.container = container
        self.on_back = on_back
        self.on_play = on_play

        self.visible = False
        self.active_tab = "worlds"
        self.worlds = []
        self.selected_world_index = None

        self.tab_buttons = {}
        self.tab_panels = {}
        self.tab_click_proxies = []
        self.image_error_proxies = []
        self.world_item_click_proxies = []
        self.modal_click_proxies = []

        self.load_worlds()
        self.add_styles()
        self.build_screen()
        self.refresh_world_list()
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
            border: none;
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
            top: 56%;
            transform: translate(-50%, -50%);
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
            inset: 64px 2% 5%;
            display: flex;
            flex-direction: column;
            gap: 14px;
            box-sizing: border-box;
            padding: 12px 8px 14px;
            background: transparent;
            border: none;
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
            gap: 8px;
            width: 100%;
            min-height: 78px;
        }

        .world-menu-tab {
            flex: 1;
            max-width: none;
            min-width: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 14px;
            padding: 12px 18px;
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

        /* WORLD LIST */

        .world-menu-world-list {
            display: none;
            flex: 1;
            min-height: 0;
            flex-direction: column;
            gap: 9px;
            overflow-y: auto;
            padding: 3px 2px 8px;
        }

        .world-menu-world-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            width: 100%;
            min-height: 68px;
            box-sizing: border-box;
            padding: 10px 16px;
            background: rgba(25, 25, 25, 0.78);
            border: 2px solid rgba(255, 255, 255, 0.16);
            color: white;
            text-align: left;
            font-family: "Mojangles", monospace;
            cursor: pointer;
        }

        .world-menu-world-item:hover {
            background: rgba(48, 48, 48, 0.92);
            border-color: rgba(255, 255, 255, 0.34);
        }

        .world-menu-world-item:focus-visible {
            outline: 2px solid #FFFFFF;
            outline-offset: 2px;
        }

        .world-menu-world-info {
            display: flex;
            flex-direction: column;
            gap: 5px;
            min-width: 0;
            text-align: left;
        }

        .world-menu-world-name {
            color: white;
            font-size: 20px;
            overflow-wrap: anywhere;
        }

        .world-menu-world-seed {
            color: #BBBBBB;
            font-size: 14px;
            overflow-wrap: anywhere;
        }

        .world-menu-world-icon {
            width: 42px;
            height: 42px;
            flex: 0 0 42px;
            object-fit: contain;
            image-rendering: pixelated;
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

        /* CREATE-WORLD POPUP */

        .world-menu-modal-overlay {
            position: absolute;
            inset: 0;
            z-index: 100;
            display: none;
            align-items: center;
            justify-content: center;
            box-sizing: border-box;
            padding: 18px;
            background: rgba(0, 0, 0, 0.72);
        }

        .world-menu-modal {
            width: 500px;
            max-width: 100%;
            box-sizing: border-box;
            padding: 22px;
            background: #292929;
            border: 2px solid #111111;
            box-shadow: 0 6px 0 rgba(0, 0, 0, 0.65);
            color: #EEEEEE;
        }

        .world-menu-modal-title {
            margin: 0 0 22px;
            color: #FFFFFF;
            font-family: "Mojangles", monospace;
            font-size: 24px;
            font-weight: normal;
            text-align: center;
            text-shadow: 2px 2px 0 #111111;
        }

        .world-menu-modal-fields {
            display: flex;
            flex-direction: column;
            gap: 16px;
        }

        .world-menu-modal-field {
            display: flex;
            flex-direction: column;
            gap: 7px;
            color: #E0E0E0;
            font-size: 17px;
        }

        .world-menu-modal-input {
            width: 100%;
            height: 43px;
            box-sizing: border-box;
            padding: 7px 10px;
            border: 2px solid #666666;
            border-radius: 0;
            outline: none;
            background: #171717;
            color: #FFFFFF;
            font-family: "Mojangles", monospace;
            font-size: 16px;
        }

        .world-menu-modal-input::placeholder {
            color: #999999;
            opacity: 1;
        }

        .world-menu-modal-input:focus {
            border-color: #BBBBBB;
            background: #202020;
        }

        .world-menu-modal-input.invalid {
            border-color: #E05A5A;
        }

        .world-menu-modal-error {
            display: none;
            margin-top: 12px;
            color: #FF7777;
            font-size: 14px;
        }

        .world-menu-modal-actions {
            display: flex;
            justify-content: flex-end;
            gap: 10px;
            margin-top: 24px;
        }

        .world-menu-modal-actions .world-menu-action {
            width: 150px;
            max-width: none;
            height: 48px;
            flex: 1;
            font-size: 17px;
            border-image-source: url(
                "game/menus/assets/ui/button_borderless_dark.png"
            );
            color: white;
        }

        .world-menu-modal-actions .world-menu-action:hover:not(:disabled) {
            border-image-source: url(
                "game/menus/assets/ui/button_borderless_lighthover.png"
            );
            color: #303030;
            filter: none;
        }

        .world-menu-modal-actions .world-menu-action:active:not(:disabled) {
            filter: brightness(0.85);
        }

        .world-menu-modal-cancel {
            color: white;
        }

        /* WORLD OPTIONS / RENAME / DELETE POPUPS */

        .world-menu-popup-view {
            display: none;
        }

        .world-menu-modal-subtitle {
            margin: -10px 0 20px;
            color: #BBBBBB;
            font-size: 16px;
            text-align: center;
            overflow-wrap: anywhere;
        }

        .world-menu-modal-message {
            color: #DDDDDD;
            font-size: 16px;
            line-height: 1.5;
            text-align: center;
            overflow-wrap: anywhere;
        }

        .world-menu-modal-option-list {
            display: flex;
            flex-direction: column;
            gap: 10px;
            margin-top: 18px;
        }

        .world-menu-modal-option-list .world-menu-action {
            width: 100%;
            max-width: none;
            height: 48px;
            border-image-source: url(
                "game/menus/assets/ui/button_borderless_dark.png"
            );
            color: white;
        }

        .world-menu-modal-option-list .world-menu-action:hover:not(:disabled) {
            border-image-source: url(
                "game/menus/assets/ui/button_borderless_lighthover.png"
            );
            color: #303030;
            filter: none;
        }

        .world-menu-modal-option-list .world-menu-action:active:not(:disabled) {
            filter: brightness(0.85);
        }

        .world-menu-modal-option-list .world-menu-action:disabled {
            opacity: 0.38;
        }

        /* A definite solid hover colour for every popup button.
           This intentionally replaces the dark nine-slice texture while hovered. */
        .world-menu-modal .world-menu-action:hover:not(:disabled) {
            border: 2px solid #B8B8B8;
            border-image: none;
            background-image: none;
            background-color: #777777;
            color: #202020;
            text-shadow: none;
            box-shadow: inset 0 0 0 1px #999999;
            filter: none;
        }

        .world-menu-modal .world-menu-action:active:not(:disabled) {
            border: 2px solid #888888;
            border-image: none;
            background-image: none;
            background-color: #555555;
            color: #FFFFFF;
            box-shadow: inset 0 0 0 1px #666666;
        }

        .world-menu-modal-actions .world-menu-danger {
            color: #FFB1B1;
        }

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

            .world-menu-modal {
                padding: 17px;
            }

            .world-menu-modal-title {
                font-size: 20px;
                margin-bottom: 17px;
            }

            .world-menu-modal-actions .world-menu-action {
                font-size: 14px;
                padding: 5px;
            }
        }
        """

        document.head.appendChild(style)

    # ----------------------------------
    # WORLD STORAGE
    # ----------------------------------

    def load_worlds(self):
        """Load the saved world names and seeds from browser storage."""
        try:
            saved = window.localStorage.getItem(WORLD_STORAGE_KEY)
            if saved is None:
                return

            loaded_worlds = json.loads(str(saved))
            if not isinstance(loaded_worlds, list):
                raise ValueError("Saved world data is not a list.")

            for world in loaded_worlds:
                if not isinstance(world, dict):
                    continue

                name = str(world.get("name", "")).strip()
                seed = str(world.get("seed", "")).strip()

                if name:
                    self.worlds.append({
                        "name": name,
                        "seed": seed,
                    })

        except Exception as error:
            print("[WorldMenu] Could not load saved worlds:", error)

    def save_worlds(self):
        """Save the current world list in browser storage."""
        try:
            window.localStorage.setItem(
                WORLD_STORAGE_KEY,
                json.dumps(self.worlds)
            )
        except Exception as error:
            print("[WorldMenu] Could not save worlds:", error)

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
        self.build_creation_popup()
        self.build_world_options_popup()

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

        self.worlds_panel = self.create_worlds_panel()

        self.friends_panel = self.create_friends_panel()

        self.servers_panel = self.create_tab_panel(
            "servers",
            "No servers added",
            "You have not added any servers yet.",
            "servers.png"
        )

    # ----------------------------------
    # WORLDS PANEL
    # ----------------------------------

    def create_worlds_panel(self):
        panel = document.createElement("div")
        panel.className = "world-menu-tab-panel"
        self.content.appendChild(panel)

        empty = document.createElement("div")
        empty.className = "world-menu-empty"
        panel.appendChild(empty)
        self.worlds_empty = empty

        empty.appendChild(
            self.make_image("worldsIcon.png", "Worlds")
        )

        heading = document.createElement("div")
        heading.className = "world-menu-empty-title"
        heading.textContent = "No worlds yet"
        empty.appendChild(heading)

        detail = document.createElement("div")
        detail.className = "world-menu-empty-description"
        detail.textContent = "Your saved worlds will appear here."
        empty.appendChild(detail)

        self.world_list = document.createElement("div")
        self.world_list.className = "world-menu-world-list"
        panel.appendChild(self.world_list)

        self.tab_panels["worlds"] = panel
        return panel

    def refresh_world_list(self):
        """Redraw the Worlds tab using the current saved world data."""
        # Release the callbacks attached to the previous set of world rows.
        for proxy in self.world_item_click_proxies:
            try:
                proxy.destroy()
            except Exception:
                pass
        self.world_item_click_proxies.clear()

        while self.world_list.firstChild:
            self.world_list.removeChild(self.world_list.firstChild)

        has_worlds = len(self.worlds) > 0
        self.worlds_empty.style.display = "none" if has_worlds else "flex"
        self.world_list.style.display = "flex" if has_worlds else "none"

        for index, world in enumerate(self.worlds):
            item = document.createElement("button")
            item.type = "button"
            item.className = "world-menu-world-item"
            item.title = "Open options for " + world["name"]
            item.setAttribute(
                "aria-label",
                "World: " + world["name"] + ". Open world options."
            )

            info = document.createElement("div")
            info.className = "world-menu-world-info"

            name = document.createElement("div")
            name.className = "world-menu-world-name"
            name.textContent = world["name"]
            info.appendChild(name)

            seed = document.createElement("div")
            seed.className = "world-menu-world-seed"
            seed.textContent = "Seed: " + str(world["seed"])
            info.appendChild(seed)

            item.appendChild(info)
            item.appendChild(
                self.make_image("worldsIcon.png", world["name"])
            )

            click_proxy = create_proxy(
                lambda event, selected=index:
                    self.open_world_options(selected)
            )
            self.world_item_click_proxies.append(click_proxy)
            item.addEventListener("click", click_proxy)

            self.world_list.appendChild(item)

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
        self.create_button.title = "Create a new world."

        self.create_click_proxy = create_proxy(
            self.open_creation_popup
        )
        self.create_button.addEventListener(
            "click", self.create_click_proxy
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
    # CREATE-WORLD POPUP
    # ----------------------------------

    def build_creation_popup(self):
        self.creation_overlay = document.createElement("div")
        self.creation_overlay.className = "world-menu-modal-overlay"
        self.root.appendChild(self.creation_overlay)

        self.creation_modal = document.createElement("div")
        self.creation_modal.className = "world-menu-modal"
        self.creation_overlay.appendChild(self.creation_modal)

        title = document.createElement("h2")
        title.className = "world-menu-modal-title"
        title.textContent = "Create New World"
        self.creation_modal.appendChild(title)

        fields = document.createElement("div")
        fields.className = "world-menu-modal-fields"
        self.creation_modal.appendChild(fields)

        name_label = document.createElement("label")
        name_label.className = "world-menu-modal-field"
        name_label.textContent = "World Name"
        fields.appendChild(name_label)

        self.world_name_input = document.createElement("input")
        self.world_name_input.type = "text"
        self.world_name_input.className = "world-menu-modal-input"
        self.world_name_input.placeholder = "Enter a world name"
        self.world_name_input.maxLength = 32
        self.world_name_input.autocomplete = "off"
        name_label.appendChild(self.world_name_input)

        seed_label = document.createElement("label")
        seed_label.className = "world-menu-modal-field"
        seed_label.textContent = "Seed"
        fields.appendChild(seed_label)

        self.world_seed_input = document.createElement("input")
        self.world_seed_input.type = "text"
        self.world_seed_input.className = "world-menu-modal-input"
        self.world_seed_input.placeholder = "Leave blank for a random seed"
        self.world_seed_input.maxLength = 64
        self.world_seed_input.autocomplete = "off"
        self.world_seed_input.setAttribute("inputmode", "numeric")
        self.seed_input_proxy = create_proxy(self.sanitize_seed_input)
        self.world_seed_input.addEventListener(
            "input", self.seed_input_proxy
        )
        seed_label.appendChild(self.world_seed_input)

        self.creation_error = document.createElement("div")
        self.creation_error.className = "world-menu-modal-error"
        self.creation_modal.appendChild(self.creation_error)

        actions = document.createElement("div")
        actions.className = "world-menu-modal-actions"
        self.creation_modal.appendChild(actions)

        self.cancel_creation_button = document.createElement("button")
        self.cancel_creation_button.type = "button"
        self.cancel_creation_button.className = (
            "world-menu-action world-menu-modal-cancel"
        )
        self.cancel_creation_button.textContent = "Cancel"
        actions.appendChild(self.cancel_creation_button)

        self.confirm_creation_button = document.createElement("button")
        self.confirm_creation_button.type = "button"
        self.confirm_creation_button.className = "world-menu-action"
        self.confirm_creation_button.textContent = "Create"
        actions.appendChild(self.confirm_creation_button)

        self.cancel_creation_proxy = create_proxy(
            self.close_creation_popup
        )
        self.confirm_creation_proxy = create_proxy(
            self.handle_create_world
        )

        self.cancel_creation_button.addEventListener(
            "click", self.cancel_creation_proxy
        )
        self.confirm_creation_button.addEventListener(
            "click", self.confirm_creation_proxy
        )

    def sanitize_seed_input(self, event=None):
        """Keep only digits and an optional minus sign at the start."""
        raw_seed = str(self.world_seed_input.value)
        cleaned = []

        for index, character in enumerate(raw_seed):
            if "0" <= character <= "9":
                cleaned.append(character)
            elif character == "-" and index == 0:
                cleaned.append(character)

        sanitized = "".join(cleaned)
        if sanitized != raw_seed:
            self.world_seed_input.value = sanitized

    def open_creation_popup(self, event=None):
        self.close_world_options()
        self.creation_error.style.display = "none"
        self.world_name_input.classList.remove("invalid")
        self.world_seed_input.classList.remove("invalid")
        self.world_name_input.value = ""
        self.world_seed_input.value = ""
        self.creation_overlay.style.display = "flex"
        self.world_name_input.focus()

    def close_creation_popup(self, event=None):
        self.creation_overlay.style.display = "none"

    def handle_create_world(self, event=None):
        name = str(self.world_name_input.value).strip()

        if not name:
            self.creation_error.textContent = "Please enter a world name."
            self.creation_error.style.display = "block"
            self.world_name_input.classList.add("invalid")
            self.world_name_input.focus()
            return

        self.sanitize_seed_input()
        seed = str(self.world_seed_input.value).strip()

        if seed == "-":
            self.creation_error.textContent = (
                "Seed must contain digits."
            )
            self.creation_error.style.display = "block"
            self.world_seed_input.classList.add("invalid")
            self.world_seed_input.focus()
            return

        self.world_seed_input.classList.remove("invalid")
        if not seed:
            seed = str(random.randint(-(2 ** 63), (2 ** 63) - 1))

        self.worlds.append({
            "name": name,
            "seed": seed,
        })

        self.save_worlds()
        self.refresh_world_list()
        self.close_creation_popup()

    # ----------------------------------
    # WORLD OPTIONS / RENAME / DELETE POPUP
    # ----------------------------------

    def add_modal_click(self, button, callback):
        proxy = create_proxy(callback)
        self.modal_click_proxies.append(proxy)
        button.addEventListener("click", proxy)

    def build_world_options_popup(self):
        self.options_overlay = document.createElement("div")
        self.options_overlay.className = "world-menu-modal-overlay"
        self.root.appendChild(self.options_overlay)

        self.options_modal = document.createElement("div")
        self.options_modal.className = "world-menu-modal"
        self.options_overlay.appendChild(self.options_modal)

        # Main options view.
        self.options_view = document.createElement("div")
        self.options_view.className = "world-menu-popup-view"
        self.options_modal.appendChild(self.options_view)

        options_title = document.createElement("h2")
        options_title.className = "world-menu-modal-title"
        options_title.textContent = "World Options"
        self.options_view.appendChild(options_title)

        self.options_world_name = document.createElement("div")
        self.options_world_name.className = "world-menu-modal-subtitle"
        self.options_view.appendChild(self.options_world_name)

        option_list = document.createElement("div")
        option_list.className = "world-menu-modal-option-list"
        self.options_view.appendChild(option_list)

        self.play_world_button = document.createElement("button")
        self.play_world_button.type = "button"
        self.play_world_button.className = "world-menu-action"
        self.play_world_button.textContent = "Play"
        self.play_world_button.disabled = self.on_play is None
        self.play_world_button.title = (
            "Start this world."
            if self.on_play is not None
            else "World loading is not connected."
        )
        option_list.appendChild(self.play_world_button)

        self.rename_world_button = document.createElement("button")
        self.rename_world_button.type = "button"
        self.rename_world_button.className = "world-menu-action"
        self.rename_world_button.textContent = "Rename"
        option_list.appendChild(self.rename_world_button)

        self.delete_world_button = document.createElement("button")
        self.delete_world_button.type = "button"
        self.delete_world_button.className = "world-menu-action"
        self.delete_world_button.textContent = "Delete"
        option_list.appendChild(self.delete_world_button)

        options_actions = document.createElement("div")
        options_actions.className = "world-menu-modal-actions"
        self.options_view.appendChild(options_actions)

        self.close_options_button = document.createElement("button")
        self.close_options_button.type = "button"
        self.close_options_button.className = (
            "world-menu-action world-menu-modal-cancel"
        )
        self.close_options_button.textContent = "Close"
        options_actions.appendChild(self.close_options_button)

        # Rename view.
        self.rename_view = document.createElement("div")
        self.rename_view.className = "world-menu-popup-view"
        self.options_modal.appendChild(self.rename_view)

        rename_title = document.createElement("h2")
        rename_title.className = "world-menu-modal-title"
        rename_title.textContent = "Rename World"
        self.rename_view.appendChild(rename_title)

        rename_fields = document.createElement("div")
        rename_fields.className = "world-menu-modal-fields"
        self.rename_view.appendChild(rename_fields)

        rename_label = document.createElement("label")
        rename_label.className = "world-menu-modal-field"
        rename_label.textContent = "World Name"
        rename_fields.appendChild(rename_label)

        self.rename_world_input = document.createElement("input")
        self.rename_world_input.type = "text"
        self.rename_world_input.className = "world-menu-modal-input"
        self.rename_world_input.maxLength = 32
        self.rename_world_input.autocomplete = "off"
        rename_label.appendChild(self.rename_world_input)

        self.rename_error = document.createElement("div")
        self.rename_error.className = "world-menu-modal-error"
        self.rename_view.appendChild(self.rename_error)

        rename_actions = document.createElement("div")
        rename_actions.className = "world-menu-modal-actions"
        self.rename_view.appendChild(rename_actions)

        self.cancel_rename_button = document.createElement("button")
        self.cancel_rename_button.type = "button"
        self.cancel_rename_button.className = (
            "world-menu-action world-menu-modal-cancel"
        )
        self.cancel_rename_button.textContent = "Cancel"
        rename_actions.appendChild(self.cancel_rename_button)

        self.save_rename_button = document.createElement("button")
        self.save_rename_button.type = "button"
        self.save_rename_button.className = "world-menu-action"
        self.save_rename_button.textContent = "Save"
        rename_actions.appendChild(self.save_rename_button)

        # Delete confirmation view.
        self.delete_view = document.createElement("div")
        self.delete_view.className = "world-menu-popup-view"
        self.options_modal.appendChild(self.delete_view)

        delete_title = document.createElement("h2")
        delete_title.className = "world-menu-modal-title"
        delete_title.textContent = "Delete World?"
        self.delete_view.appendChild(delete_title)

        self.delete_message = document.createElement("div")
        self.delete_message.className = "world-menu-modal-message"
        self.delete_view.appendChild(self.delete_message)

        delete_actions = document.createElement("div")
        delete_actions.className = "world-menu-modal-actions"
        self.delete_view.appendChild(delete_actions)

        self.cancel_delete_button = document.createElement("button")
        self.cancel_delete_button.type = "button"
        self.cancel_delete_button.className = (
            "world-menu-action world-menu-modal-cancel"
        )
        self.cancel_delete_button.textContent = "Cancel"
        delete_actions.appendChild(self.cancel_delete_button)

        self.confirm_delete_button = document.createElement("button")
        self.confirm_delete_button.type = "button"
        self.confirm_delete_button.className = (
            "world-menu-action world-menu-danger"
        )
        self.confirm_delete_button.textContent = "Delete World"
        delete_actions.appendChild(self.confirm_delete_button)

        # One set of persistent callbacks for these views.
        self.add_modal_click(
            self.play_world_button, self.handle_play_world
        )
        self.add_modal_click(
            self.rename_world_button, self.open_rename_view
        )
        self.add_modal_click(
            self.delete_world_button, self.open_delete_view
        )
        self.add_modal_click(
            self.close_options_button, self.close_world_options
        )
        self.add_modal_click(
            self.cancel_rename_button, self.return_to_world_options
        )
        self.add_modal_click(
            self.save_rename_button, self.handle_save_rename
        )
        self.add_modal_click(
            self.cancel_delete_button, self.return_to_world_options
        )
        self.add_modal_click(
            self.confirm_delete_button, self.handle_confirm_delete
        )

    def set_options_view(self, view_name):
        self.options_view.style.display = (
            "block" if view_name == "options" else "none"
        )
        self.rename_view.style.display = (
            "block" if view_name == "rename" else "none"
        )
        self.delete_view.style.display = (
            "block" if view_name == "delete" else "none"
        )

    def open_world_options(self, world_index):
        if world_index < 0 or world_index >= len(self.worlds):
            return

        self.close_creation_popup()
        self.selected_world_index = world_index
        self.options_world_name.textContent = self.worlds[world_index]["name"]
        self.set_options_view("options")
        self.options_overlay.style.display = "flex"

    def handle_play_world(self, event=None):
        """Pass the selected world's saved name and seed to the game."""
        index = self.selected_world_index

        if index is None or index < 0 or index >= len(self.worlds):
            return

        if self.on_play is None:
            print("[WorldMenu] Play callback is not connected.")
            return

        world_data = dict(self.worlds[index])
        print(
            "[WorldMenu] Starting world:",
            world_data.get("name"),
            "seed:",
            world_data.get("seed")
        )

        self.on_play(world_data)

    def close_world_options(self, event=None):
        self.options_overlay.style.display = "none"
        self.selected_world_index = None

    def return_to_world_options(self, event=None):
        index = self.selected_world_index
        if index is None or index >= len(self.worlds):
            self.close_world_options()
            return

        self.options_world_name.textContent = self.worlds[index]["name"]
        self.set_options_view("options")

    def open_rename_view(self, event=None):
        index = self.selected_world_index
        if index is None or index >= len(self.worlds):
            self.close_world_options()
            return

        self.rename_world_input.value = self.worlds[index]["name"]
        self.rename_error.style.display = "none"
        self.rename_world_input.classList.remove("invalid")
        self.set_options_view("rename")
        self.rename_world_input.focus()
        self.rename_world_input.select()

    def handle_save_rename(self, event=None):
        index = self.selected_world_index
        if index is None or index >= len(self.worlds):
            self.close_world_options()
            return

        new_name = str(self.rename_world_input.value).strip()
        if not new_name:
            self.rename_error.textContent = "Please enter a world name."
            self.rename_error.style.display = "block"
            self.rename_world_input.classList.add("invalid")
            self.rename_world_input.focus()
            return

        self.worlds[index]["name"] = new_name
        self.save_worlds()
        self.refresh_world_list()
        self.options_world_name.textContent = new_name
        self.set_options_view("options")

    def open_delete_view(self, event=None):
        index = self.selected_world_index
        if index is None or index >= len(self.worlds):
            self.close_world_options()
            return

        name = self.worlds[index]["name"]
        self.delete_message.textContent = (
            'Are you sure you want to delete "' + name + '"? '
            "This cannot be undone."
        )
        self.set_options_view("delete")

    def handle_confirm_delete(self, event=None):
        index = self.selected_world_index
        if index is None or index >= len(self.worlds):
            self.close_world_options()
            return

        del self.worlds[index]
        self.save_worlds()
        self.refresh_world_list()
        self.close_world_options()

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
        self.close_creation_popup()
        self.close_world_options()
        self.select_tab("worlds")

    def hide(self):
        self.close_creation_popup()
        self.close_world_options()
        self.root.style.display = "none"
        self.visible = False

    # ----------------------------------
    # BACK
    # ----------------------------------

    def handle_back(self, event=None):
        self.on_back()
