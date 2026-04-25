import logging
import tkinter as tk
from tkinter import ttk

from .rom_manager import ROMManagerGUI


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RetroTools(tk.Tk):

    def __init__(self):
        super().__init__()

        self.title("Retro Tools")
        self.resizable(width=True, height=True)
        self.geometry("400x200")

        self.style = ttk.Style(self)
        self.style.theme_use("classic")

        self.config(bg=self.style.lookup("TFrame", "background"))

        self.rom_manager_button = ttk.Button(
            self,
            text="Open ROM Manager",
            command=self._open_rom_manager
        )
        self.rom_manager_button.pack(expand=True)

    def _open_rom_manager(self):
        logger.info("Opening ROMManager")
        ROMManagerGUI(self)
