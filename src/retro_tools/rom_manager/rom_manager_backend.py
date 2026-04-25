import os
import glob
import hashlib
import logging
from tqdm import tqdm
from typing import List
from nltk import edit_distance
from collections import defaultdict

from ..const import FILE_EXT_TO_SYSTEM, SYSTEM_TO_FILE_EXT, SystemEnum
from .data_models import FoundROMModel, ROMInfoModel, ValidationResultsModel


logger = logging.getLogger(__name__)

class ROMManagerBackend:

    def __init__(self):
        self.roms: List[FoundROMModel] = []
        self.per_system_validation_results = {}
        self.checksums = self._load_dat_files()

    @staticmethod
    def _load_dat_files():
        checksums = {}
        if not os.path.isdir("dat"):
            raise NotADirectoryError("DAT folder not found")
        for dat_file in tqdm(glob.glob("dat/*.tsv"), desc="Loading DAT files"):
            system = dat_file.split("/")[-1].replace(".tsv", "")
            checksums[system] = {}
            with open(dat_file, "r") as _f:
                for line in _f:
                    checksum, game = line.strip().split("\t")
                    checksums[system][checksum] = game
        return checksums

    @staticmethod
    def infer_rom_system(rom_fpath):
        rom_ext = rom_fpath.split(".")[-1]
        return FILE_EXT_TO_SYSTEM[rom_ext].value

    def rename_rom(self, rom_idx: int):
        rom = self.roms[rom_idx]
        proposed_name = rom.ui_elements.get_proposed_name()
        extension = f".{SYSTEM_TO_FILE_EXT[SystemEnum(rom.system)]}"

        # Make sure the ROM is validated and the name is wrong
        if rom.validation_results.is_validated_once and (not rom.validation_results.is_no_intro_name or proposed_name):
            # Always take proposed name
            if proposed_name:
                logger.info(f"Found user-entered name; using it directly to rename \"{rom.rom_info.file_name}\"")
                new_name = proposed_name
            else:
                # Try to find the ROM name by checksum
                try:
                    logger.info(f"Searching for no_intro name for \"{rom.rom_info.file_name}\" based on checksum")
                    new_name = self.checksums[rom.system][rom.validation_results.checksum]
                    logger.info(f"Found no_intro name for \"{rom.rom_info.file_name}\": \"{new_name}\"")
                except KeyError:
                    logger.info(f"Could not find no_intro name for \"{rom.rom_info.file_name}\" using checksum; backing off to edit distance")
                    # Fallback to edit distance based search
                    edit_distance_results = defaultdict(set)
                    for rom_name in tqdm(self.checksums[rom.system].values(), desc=f"Searching for best no_intro name for \"{rom.rom_info.file_name}\""):
                        edit_dist = edit_distance(rom.rom_info.file_name, rom_name)
                        edit_distance_results[edit_dist].add(rom_name)
                    min_distance = min(list(edit_distance_results.keys()))
                    # Pick 1 of the results (user dialog later, probably)
                    new_name = list(edit_distance_results[min_distance])[0]
                    logger.info(f"Minimum edit distance for \"{rom.rom_info.file_name}\" is {min_distance} with {len(edit_distance_results[min_distance])} ROM names; selected \"{new_name}\"")
                # Add new name into the rename box, so the user can make changes, if needed
                rom.ui_elements.rename_box_string_var.set(new_name)

            if not new_name.endswith(extension):
                new_name += extension

            # Rename the file and set UI elements
            orig_path = self.roms[rom_idx].rom_info.file_path
            new_path = f'{orig_path.replace(self.roms[rom_idx].rom_info.file_name, "")}{new_name}'
            os.rename(orig_path, new_path)
            rom.rom_info.file_name = new_name
            rom.rom_info.file_path = new_path
            rom.set_is_valid_no_intro_name(True)
            rom.set_validation_summary()

    def clear_roms(self):
        for rom in self.roms:
            rom.ui_elements.destroy_all_ui_elements()
        self.roms = []

    def load_roms(self, rom_directory: str, start_index: int, ui_elements_constructor):
        # Show ROMs
        rom_index = start_index
        for curr_dir, _, roms in tqdm(os.walk(rom_directory), desc=f"Loading ROMs from \"{rom_directory}\""):
            for rom in sorted(roms):

                # Check that the file extension is supported
                rom_ext = rom.split(".")[-1]
                if rom_ext not in FILE_EXT_TO_SYSTEM.keys():
                    continue

                rom_fpath = f"{curr_dir}/{rom}"

                # Track the ROM object with its UI elements
                new_rom = FoundROMModel(
                    rom_info=ROMInfoModel(
                        file_name=rom,
                        file_path=rom_fpath
                    ),
                    validation_results=ValidationResultsModel()
                )

                # Add the UI elements
                new_rom.ui_elements = ui_elements_constructor(new_rom, rom_index)

                self.roms.append(new_rom)
                rom_index += 1

    def validate_rom(self, rom: FoundROMModel):
        rom_fpath = rom.rom_info.file_path
        system = rom.system
        if system not in self.per_system_validation_results.keys():
            self.per_system_validation_results[system] = {"valid_checksum": 0, "no_intro_name": 0, "total": 0}

        # Clear the rename box
        rom.ui_elements.reset_user_entry_fields()

        # Get the file's sha1sum
        with open(rom_fpath, "rb") as _r:
            digest = hashlib.file_digest(_r, "sha1").hexdigest()
        rom.validation_results.checksum = digest

        # Check that the sha1sum is in the system's DAT file, and check the file name
        rom.set_is_valid_checksum(digest in self.checksums[system].keys())
        if rom.validation_results.is_valid_checksum:
            self.per_system_validation_results[system]["valid_checksum"] += 1
            rom.set_is_valid_no_intro_name(rom.rom_info.file_name == self.checksums[system][digest])
        else:
            rom.set_is_valid_no_intro_name(rom.rom_info.file_name in self.checksums[system].values())
        if rom.validation_results.is_no_intro_name:
            self.per_system_validation_results[system]["no_intro_name"] += 1

        rom.set_validation_summary()
        self.per_system_validation_results[system]["total"] += 1

        rom.validation_results.is_validated_once = True
