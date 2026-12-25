import shutil

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

analysis = Analysis(
    ["songsnitch/__main__.py"],
    pathex=["."],
    datas=[("songsnitch/ui", "songsnitch/ui"), *collect_data_files("soundcard")],
    hiddenimports=collect_submodules("winrt"),
    excludes=["tkinter", "unittest", "pydoc", "PIL.ImageQt", "PyQt5", "PyQt6", "PySide6", "gi", "cefpython3"],
)
archive = PYZ(analysis.pure)
executable = EXE(
    archive,
    analysis.scripts,
    exclude_binaries=True,
    name="SongSnitch",
    icon="songsnitch/ui/icon.ico",
    version="version_info.txt",
    console=False,
)
COLLECT(executable, analysis.binaries, analysis.datas, name="SongSnitch")

# .NET only reads this file from next to the executable
shutil.copy("SongSnitch.exe.config", f"{DISTPATH}/SongSnitch")
