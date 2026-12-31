
print("WORLD MENU VERSION 1")

from js import document
from pyodide.ffi import create_proxy


class WorldMenu:
    def __init__(self, container, on_back):
        self.container = container
        self.on_back = on_back
        self.visible = False

        # ----------------------------------
        # STYLING
        # ----------------------------------

        style = document.createElement("style")

        style.textContent = """
        .world-menu-screen {
            position: absolute;
            inset: 0;
            z-index: 50;
            display: none;
            background: rgba(0, 0, 0, 0.15);
            font-family: "Mojangles", monospace;
            color: white;
        }

        .world-menu-panel {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);

            width: 88%;
            max-width: 1000px;
            height: 70%;
            max-height: 520px;
            min-height: 300px;

            box-sizing: border-box;
            padding: 24px;

            display: flex;
            flex-direction: column;
            gap: 18px;

            background: rgba(45, 45, 45, 0.94);
            border: 2px solid #111111;
            box-shadow: 0 4px 0 rgba(0, 0, 0, 0.5);
        }

        .world-menu-title {
            margin: 0;
            text-align: center;
            font-family: "Mojangles", monospace;
            font-size: 32px;
            font-weight: normal;
            color: white;
            text-shadow: 2px 2px 0 #303030;
        }

        .world-menu-list {
            flex: 1;
            min-height: 0;

            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 12px;

            background: rgba(15, 15, 15, 0.35);
            border: 2px solid #171717;
            color: #DDDDDD;
            text-align: center;
        }

        .world-menu-empty-title {
            font-size: 25px;
            color: #FFFFFF;
        }

        .world-menu-empty-description {
            font-size: 17px;
            color: #BBBBBB;
        }

        .world-menu-actions {
            display: flex;
            justify-content: center;
            gap: 18px;
        }

        .world-menu-button {
            width: 220px;
            max-width: 45%;
            height: 56px;

            box-sizing: border-box;
            border: 5px solid transparent;

            border-image-source: url("game/menus/assets/buttons/classic-button.png");
            border-image-slice: 1 fill;
            border-image-width: 5px;
            border-image-repeat: stretch;

            background-color: #C6C6C6;
            outline: 1px solid #000000;
            outline-offset: 0;

            color: #454545;
            font-family: "Mojangles", monospace;
            font-size: 21px;
            text-shadow: 1px 1px 0 rgba(0, 0, 0, 0.12);

            cursor: pointer;
        }

        .world-menu-button:hover {
            border-image-source: url("game/menus/assets/buttons/classic-button-hover.png");
        }

        .world-menu-button:active {
            border-image-source: url("game/menus/assets/buttons/classic-button-pressed.png");
            color: white;
        }

        .world-menu-button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }

        @media (max-width: 600px) {
            .world-menu-panel {
                width: 94%;
                padding: 14px;
                gap: 12px;
            }

            .world-menu-actions {
                gap: 10px;
            }

            .world-menu-button {
                font-size: 17px;
                height: 48px;
            }
        }
        """

        document.head.appendChild(style)

        # ----------------------------------
        # ROOT SCREEN
        # ----------------------------------

        self.root = document.createElement("div")
        self.root.className = "world-menu-screen"

        self.container.appendChild(self.root)

        # ----------------------------------
        # MAIN PANEL
        # ----------------------------------

        self.panel = document.createElement("div")
        self.panel.className = "world-menu-panel"

        self.root.appendChild(self.panel)

        # Title
        self.title = document.createElement("h1")
        self.title.className = "world-menu-title"
        self.title.textContent = "Select World"

        self.panel.appendChild(self.title)

        # ----------------------------------
        # WORLD LIST
        # ----------------------------------

        self.world_list = document.createElement("div")
        self.world_list.className = "world-menu-list"

        self.panel.appendChild(self.world_list)

        self.empty_title = document.createElement("div")
        self.empty_title.className = "world-menu-empty-title"
        self.empty_title.textContent = "No worlds yet"

        self.world_list.appendChild(self.empty_title)

        self.empty_description = document.createElement("div")
        self.empty_description.className = (
            "world-menu-empty-description"
        )
        self.empty_description.textContent = (
            "Create a world to get started."
        )

        self.world_list.appendChild(self.empty_description)

        # ----------------------------------
        # ACTION BUTTONS
        # ----------------------------------

        self.actions = document.createElement("div")
        self.actions.className = "world-menu-actions"

        self.panel.appendChild(self.actions)

        # Create New button
        self.create_button = document.createElement("button")
        self.create_button.type = "button"
        self.create_button.className = "world-menu-button"
        self.create_button.textContent = "Create New"
        self.create_button.disabled = True
        self.create_button.title = "World creation is not implemented yet."

        self.actions.appendChild(self.create_button)

        # Back button
        self.back_button = document.createElement("button")
        self.back_button.type = "button"
        self.back_button.className = "world-menu-button"
        self.back_button.textContent = "Back"

        self.back_click_proxy = create_proxy(self.handle_back)

        self.back_button.addEventListener(
            "click",
            self.back_click_proxy
        )

        self.actions.appendChild(self.back_button)

    # ----------------------------------
    # SHOW / HIDE
    # ----------------------------------

    def show(self):
        self.root.style.display = "block"
        self.visible = True

    def hide(self):
        self.root.style.display = "none"
        self.visible = False

    # ----------------------------------
    # BACK BUTTON
    # ----------------------------------

    def handle_back(self, event=None):
        self.on_back()
