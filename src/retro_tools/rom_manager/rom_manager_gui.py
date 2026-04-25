import logging
from tqdm import tqdm
from functools import partial

import tkinter as tk
from tkinter import ttk
from tkinter import filedialog as fd
from tkinter.messagebox import showinfo

from ..const import SYSTEMS
from .rom_manager_backend import ROMManagerBackend
from .data_models import FoundROMModel, ROMGUIElementsModel, ROMSystemOptionMenu


logger = logging.getLogger(__name__)

class ROMManagerGUI(tk.Toplevel):

    def __init__(self, master=None):
        super().__init__(master)

        self.backend = ROMManagerBackend()

        self.title("ROM Manager")
        self.resizable(width=True, height=True)
        self.geometry("1600x800")

        self.style = ttk.Style(self)
        self.style.theme_use("classic")

        self.config(bg=self._get_theme_option_value("background"))

        # Main container grid
        self.rowconfigure(0, weight=10)
        self.rowconfigure(1, weight=10)
        self.rowconfigure(2, weight=1)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=10)

        # Notebook for output tabs
        self.rom_notebook = ttk.Notebook(self)
        self.rom_notebook.grid(column=1, row=0, sticky=tk.NSEW, rowspan=2)

        # Rom frame outer setup and grid
        self.rom_frame_outer = ttk.Frame(self.rom_notebook)
        self.rom_notebook.add(self.rom_frame_outer, text="All ROMs")
        self.rom_frame_outer.grid_rowconfigure(0, weight=1)
        # Column for canvas
        self.rom_frame_outer.grid_columnconfigure(0, weight=10)
        # Column for scrollbar
        self.rom_frame_outer.grid_columnconfigure(1, weight=1)

        # ROM frame canvas setup
        self.rom_frame_canvas = tk.Canvas(self.rom_frame_outer, background=self._get_theme_option_value("background"))
        self.rom_frame_canvas.grid(column=0, row=0, sticky=tk.NSEW)

        # ROM frame scrollbar
        self.rom_frame_scrollbar = ttk.Scrollbar(
            self.rom_frame_outer, orient="vertical", command=self.rom_frame_canvas.yview
        )
        self.rom_frame_scrollbar.grid(row=0, column=1, sticky=tk.NS, pady=3, rowspan=2)

        # ROM frame inner setup and grid
        self.rom_frame_inner = ttk.Frame(self.rom_frame_canvas)
        self.rom_frame_inner.bind(
            "<Configure>",
            lambda e: self.rom_frame_canvas.configure(
                scrollregion=self.rom_frame_canvas.bbox("all")
            )
        )
        self.rom_frame_canvas.create_window((0, 0), window=self.rom_frame_inner, anchor="nw")
        self.rom_frame_canvas.configure(yscrollcommand=self.rom_frame_scrollbar.set)
        self.rom_frame_inner.grid_columnconfigure(0, weight=1)
        self.rom_frame_inner.grid_columnconfigure(1, weight=1)
        self.rom_frame_inner.grid_columnconfigure(2, weight=1)
        self.rom_frame_inner.grid_columnconfigure(3, weight=1)
        self.rom_frame_inner.grid_columnconfigure(4, weight=1)
        self.rom_frame_inner.grid_columnconfigure(5, weight=1)

        # ROM summary frame outer setup and grid
        self.rom_summary_frame_outer = ttk.Frame(self.rom_notebook)
        self.rom_notebook.add(self.rom_summary_frame_outer, text="ROM Validation Summary")
        self.rom_summary_frame_outer.grid_rowconfigure(0, weight=1)
        # Column for canvas
        self.rom_summary_frame_outer.grid_columnconfigure(0, weight=10)
        # Column for scrollbar
        self.rom_summary_frame_outer.grid_columnconfigure(1, weight=1)

        # ROM summary frame canvas setup
        self.rom_summary_frame_canvas = tk.Canvas(self.rom_summary_frame_outer, background=self._get_theme_option_value("background"))
        self.rom_summary_frame_canvas.grid(row=0, column=0, sticky=tk.NSEW)

        # ROM summary frame scrollbar
        self.rom_summary_frame_scrollbar = ttk.Scrollbar(
            self.rom_summary_frame_outer,
            orient="vertical",
            command=self.rom_summary_frame_canvas.yview
        )
        self.rom_summary_frame_scrollbar.grid(row=0, column=1, sticky=tk.NS, pady=3, rowspan=2)

        # ROM summary frame inner setup and grid
        self.rom_summary_frame_inner = ttk.Frame(self.rom_summary_frame_canvas)
        self.rom_summary_frame_inner.bind(
            "<Configure>",
            lambda e: self.rom_summary_frame_canvas.configure(
                scrollregion=self.rom_summary_frame_canvas.bbox("all")
            )
        )
        self.rom_summary_frame_canvas.create_window((0, 0), window=self.rom_summary_frame_inner, anchor="nw")
        self.rom_summary_frame_canvas.configure(yscrollcommand=self.rom_summary_frame_scrollbar.set)
        self.rom_summary_frame_inner.grid_columnconfigure(0, weight=1, pad=50)
        self.rom_summary_frame_inner.grid_columnconfigure(1, weight=1, pad=50)
        self.rom_summary_frame_inner.grid_columnconfigure(2, weight=1, pad=50)
        self.rom_summary_frame_inner.grid_columnconfigure(3, weight=1, pad=50)

        # Progress bar
        self.rom_frame_pb = ttk.Progressbar(self, orient="horizontal", mode="determinate")
        self.rom_frame_pb.grid(column=0, row=2, sticky=tk.EW, padx=5, pady=5, columnspan=2)

        # Buttons
        self.open_rom_dir_button = ttk.Button(
            self,
            text="Open ROM Directory",
            command=self._select_rom_directory_and_load_roms
        )
        self.open_rom_dir_button.grid(column=0, row=0, sticky=tk.EW, padx=5, pady=5)
        self.validate_rom_button = ttk.Button(
            self,
            text="Validate ROMs",
            command=self._run_validation
        )
        self.validate_rom_button.grid(column=0, row=1, sticky=tk.EW, padx=5, pady=5)

    def _get_theme_option_value(self, theme_option: str) -> str:
        if theme_option == "background":
            return self.style.lookup("TFrame", "background")
        elif theme_option == "foreground":
            return self.style.lookup("TFrame", "foreground")
        raise NotImplementedError(f"Theme option \"{theme_option}\" is not yet implemented")

    def _enable_disable_rename_box(self, *args):
        self.backend.roms[args[0]].ui_elements.enable_disable_rename_box()

    def _rename_rom(self, row_idx: int):
        self.backend.rename_rom(row_idx)

    def construct_rom_ui_elements(self, rom: FoundROMModel, row_idx):
        # Add a row
        self.rom_frame_inner.grid_rowconfigure(row_idx, weight=1)

        # Add a label for the ROM name
        rom_label = tk.Label(
            self.rom_frame_inner,
            text=rom.rom_info.file_name,
            background=self._get_theme_option_value("background"),
            foreground=self._get_theme_option_value("foreground")
        )
        rom_label.grid(row=row_idx, column=0, sticky=tk.EW)

        # Add system dropdown
        rom_system = self.backend.infer_rom_system(rom.rom_info.file_path)
        option_string_var = tk.StringVar(self.rom_frame_inner)
        rom_sys_option_menu = ttk.OptionMenu(
            self.rom_frame_inner,
            option_string_var,
            rom_system,
            *SYSTEMS
        )
        rom_sys_option_menu.grid(row=row_idx, column=1, sticky=tk.EW)

        # Add labels for validation results
        checksum_label = tk.Label(
            self.rom_frame_inner,
            text="NOT VALIDATED",
            background=self._get_theme_option_value("background"),
            foreground=self._get_theme_option_value("foreground")
        )
        checksum_label.grid(row=row_idx, column=2, sticky=tk.EW)
        no_intro_name_label = tk.Label(
            self.rom_frame_inner,
            text="NOT VALIDATED",
            background=self._get_theme_option_value("background"),
            foreground=self._get_theme_option_value("foreground")
        )
        no_intro_name_label.grid(row=row_idx, column=3, sticky=tk.EW)

        # Add a rename button & text box
        rename_button = ttk.Button(
            self.rom_frame_inner,
            text="Rename ROMs",
            state="disabled",
            command=partial(self._rename_rom, row_idx-1)
        )
        rename_button.grid(row=row_idx, column=4, sticky=tk.EW, padx=5, pady=5)
        rename_string_var = tk.StringVar()
        rename_string_var.trace_add("write", partial(self._enable_disable_rename_box, row_idx - 1))
        rename_box = ttk.Entry(self.rom_frame_inner, textvariable=rename_string_var, width=50)
        rename_box.grid(row=row_idx, column=5, sticky=tk.EW)

        return ROMGUIElementsModel(
            name_label=rom_label,
            rom_system_option_menu=ROMSystemOptionMenu(
                rom_system_option_meny_string_var=option_string_var,
                rom_system_option_menu=rom_sys_option_menu
            ),
            checksum_label=checksum_label,
            no_intro_name_label=no_intro_name_label,
            rename_button=rename_button,
            rename_box_string_var=rename_string_var,
            rename_box=rename_box
        )

    def _select_rom_directory_and_load_roms(self):
        # Clean up if necessary
        self.backend.clear_roms()

        # Get the ROM directory
        rom_dir = fd.askdirectory()

        # Add header row
        self.rom_frame_inner.grid_rowconfigure(0, weight=1)
        for idx, header in enumerate(["ROM Name", "System", "Checksum", "No-Intro Name", "", "New Name"]):
            header_label = ttk.Label(self.rom_frame_inner, text=header)
            header_label.grid(column=idx, row=0)
        self.backend.load_roms(rom_dir, 1, self.construct_rom_ui_elements)
        logging.info(f"Found {len(self.backend.roms)} ROMs")

    def _render_per_system_validation_results(self):
        # Add header row
        self.rom_summary_frame_inner.grid_rowconfigure(0, weight=1, pad=10)
        for idx, header in enumerate(["System", "Valid Checksums", "No-Intro Name", "Total ROMs"]):
            header_label = ttk.Label(self.rom_summary_frame_inner, text=header)
            header_label.grid(column=idx, row=0)

        for row_idx, (system, results) in enumerate(sorted(self.per_system_validation_results.items())):
            self.rom_summary_frame_inner.grid_rowconfigure(row_idx+1, weight=1, pad=10)
            system_label = ttk.Label(self.rom_summary_frame_inner, text=system)
            system_label.grid(row=row_idx+1, column=0)

            system_valid_count_label = ttk.Label(self.rom_summary_frame_inner, text=f'{results["valid_checksum"]} ({round((results["valid_checksum"] / results["total"]) * 100, 2)}%)')
            system_valid_count_label.grid(row=row_idx+1, column=1)

            system_valid_count_total = ttk.Label(self.rom_summary_frame_inner, text=f'{results["no_intro_name"]} ({round((results["no_intro_name"] / results["total"]) * 100, 2)}%)')
            system_valid_count_total.grid(row=row_idx+1, column=2)

            system_valid_count_total = ttk.Label(self.rom_summary_frame_inner, text=results["total"])
            system_valid_count_total.grid(row=row_idx+1, column=3)

    def _run_validation(self):
        if not self.backend.roms:
            showinfo(
                title="Error",
                message="Cannot run validation before selecting a ROM directory"
            )
        else:
            self.per_system_validation_results = {}
            self.rom_frame_pb["maximum"] = len(self.backend.roms)
            for idx, rom in tqdm(enumerate(self.backend.roms), desc="Validating ROMs"):
                rom.ui_elements.name_label.config(bg="yellow")
                self.rom_frame_pb["value"] = idx + 1
                self.update_idletasks()
                self.backend.validate_rom(rom)

            self._render_per_system_validation_results()
