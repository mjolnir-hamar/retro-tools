from enum import Enum


class SystemEnum(Enum):
    NES = "nes"
    SNES = "snes"
    GB = "gb"
    GBC = "gbc"
    GBA = "gba"
    NDS = "nds"
    GENESIS = "genesis"
    N64 = "n64"

SYSTEMS = [system.value for system in SystemEnum]

FILE_EXT_TO_SYSTEM = {
    "nes": SystemEnum.NES,
    "sfc": SystemEnum.SNES,
    "gb": SystemEnum.GB,
    "gbc": SystemEnum.GBC,
    "gba": SystemEnum.GBA,
    "nds": SystemEnum.NDS,
    "md": SystemEnum.GENESIS,
    "z64": SystemEnum.N64
}

SYSTEM_TO_FILE_EXT = {system: file_ext for file_ext, system in FILE_EXT_TO_SYSTEM.items()}
