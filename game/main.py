print("Version: 1")
import os
from pyscript import document
from menus.code.main_menu import start

menu = start()

def discover_modules():

    modules = []

    for root, dirs, files in os.walk("."):

        dirs[:] = [
            folder for folder in dirs
            if folder != "__pycache__"
        ]

        for filename in files:

            if filename.endswith(".py"):
                path = os.path.join(root, filename)
                modules.append(path)

    return sorted(modules)


def display_modules(modules):

    output = "MINECRAFT 2 MODULE DISCOVERY\n\n"

    for module in modules:
        output += f"[FOUND] {module}\n"

    output += f"\nTotal Python files: {len(modules)}"

    document.getElementById("status").innerText = output


def main():

    modules = discover_modules()
    display_modules(modules)


if __name__ == "__main__":
    main()
