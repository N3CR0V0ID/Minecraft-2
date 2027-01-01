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
