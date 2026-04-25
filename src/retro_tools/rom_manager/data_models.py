from typing import Any
from pydantic import BaseModel, Field, computed_field


class ROMInfoModel(BaseModel):
    file_name: str
    file_path: str

class ROMSystemOptionMenu(BaseModel):
    rom_system_option_meny_string_var: Any
    rom_system_option_menu: Any

class ROMGUIElementsModel(BaseModel):
    name_label: Any
    rom_system_option_menu: ROMSystemOptionMenu
    checksum_label: Any
    no_intro_name_label: Any
    rename_button: Any
    rename_box_string_var: Any
    rename_box: Any

    def destroy_all_ui_elements(self):
        self.name_label.destroy()
        self.rom_system_option_menu.rom_system_option_menu.destroy()
        self.checksum_label.destroy()
        self.no_intro_name_label.destroy()
        self.rename_button.destroy()
        self.rename_box.destroy()

    def set_checksum_label(self, is_valid: bool):
        if is_valid:
            self.checksum_label.config(text="VALID CHECKSUM", bg="green", fg="white")
        else:
            self.checksum_label.config(text="INVALID CHECKSUM", bg="red", fg="white")

    def set_no_intro_name_label(self, is_valid: bool):
        if is_valid:
            self.no_intro_name_label.config(text="VALID NOINTRO NAME", bg="green", fg="white")
            self.rename_button.config(state="disabled")
        else:
            self.no_intro_name_label.config(text="INVALID NOINTRO NAME", bg="red", fg="white")
            self.rename_button.config(state="active")

    def set_name_label_on_validation_results(self, rom_info: ROMInfoModel, validation_results: ValidationResultsModel):
        self.name_label.config(text=rom_info.file_name)
        if validation_results.is_valid:
            self.name_label.config(bg="green", fg="white")
        elif validation_results.is_valid_checksum or validation_results.is_no_intro_name:
            self.name_label.config(bg="orange", fg="black")
        else:
            self.name_label.config(bg="red", fg="white")

    def get_proposed_name(self) -> str:
        return self.rename_box_string_var.get()

    def enable_disable_rename_box(self):
        if self.get_proposed_name():
            self.rename_button.config(state="enabled")
        else:
            self.rename_button.config(state="disabled")

    def reset_user_entry_fields(self):
        self.rename_box_string_var.set("")


class ValidationResultsModel(BaseModel):
    is_validated_once: bool = Field(False)
    is_valid_checksum: bool = Field(False)
    is_no_intro_name: bool = Field(False)
    checksum: str = Field(None)

    @computed_field
    @property
    def is_valid(self) -> bool:
        return self.is_valid_checksum and self.is_no_intro_name

class FoundROMModel(BaseModel):
    rom_info: ROMInfoModel
    ui_elements: ROMGUIElementsModel | None = Field(None)
    validation_results: ValidationResultsModel

    @computed_field
    @property
    def system(self) -> str:
        return self.ui_elements.rom_system_option_menu.rom_system_option_meny_string_var.get()

    def set_is_valid_checksum(self, is_valid: bool):
        self.validation_results.is_valid_checksum = is_valid
        self.ui_elements.set_checksum_label(is_valid)

    def set_is_valid_no_intro_name(self, is_valid: bool):
        self.validation_results.is_no_intro_name = is_valid
        self.ui_elements.set_no_intro_name_label(is_valid)

    def set_validation_summary(self):
        self.ui_elements.set_name_label_on_validation_results(self.rom_info, self.validation_results)
