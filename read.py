from configparser import ConfigParser
from argparse import ArgumentParser, Namespace
from copy import deepcopy
from os import listdir, getcwd, sep
from os.path import exists, isdir, isfile, join, expanduser, relpath
from sys import exit as ex
from typing import Any, Literal, LiteralString, List, Optional, Tuple, Union

e = None
try:
    from pyperclip import copy  # type: ignore
except ImportError as error:
    e = error

    def copy(text: str) -> Literal[True]:
        print(
            "Couldn't copy the struture:",
            f"\033[31;1m{type(e).__name__}:\033[m {e}",
            sep="\n")
        return True if text else True  # bypassing the return issue

# constants
READFROM: set[str] = {".readin", ".conf", ".config", ".ini"}
DEFAULT_CONFIG: dict[str, Any] = {"path": getcwd(), "ignore": [".readin"],
                                  "copy": True, "showhidden": False,
                                  "hideuser": False, "gitignore": False}

# args config
parser = ArgumentParser(
    description="Read and return the current folder structure.")

parser.add_argument("-d", "--default", action="store_true", default=None,
                    help="If will not use the config file.")

parser.add_argument("-c", "--copy", action="store_true", default=None,
                    help="Copy the generated folder structure.")

parser.add_argument("-p", "--path", default=None,
                    type=str, help="Folder to be read.")

parser.add_argument("-i", "--ignore", type=str, nargs="+", default=None,
                    help="Folders, files and extensions that will be ignored.")

parser.add_argument("-sh", "--show_hidden", "--show-hidden",
                    "--showhidden", default=None, action="store_true",
                    help="Show hidden files and folders.")

parser.add_argument("-hu", "--hide_user", "--hide-user", "--hideuser",
                    default=None, action="store_true",
                    help="Hides the user's folder name.")

parser.add_argument("-gi", "--git_ignore", "--git-ignore", "--gitignore",
                    default=None, action="store_true",
                    help="Ignore folders using the file .gitignore")

args: Namespace = parser.parse_args()
args_config: dict[str, Any] = {
    "path": args.path, "ignore": args.ignore or [],
    "default": args.default, "copy": args.copy,
    "showhidden": args.show_hidden, "hideuser": args.hide_user,
    "gitignore": args.git_ignore
}
del args


# file config
if args_config["default"]:
    file_config: dict[str, Any] = deepcopy(DEFAULT_CONFIG)
else:
    # config parser
    config_parser = ConfigParser()
    for filename in READFROM:
        if exists(filename):
            config_parser.read(filename)

    file_config = {
        "path":
            config_parser.get("readin", "path",
                              fallback=None),
        "showhidden":
            config_parser.getboolean(
                "readin", "showhidden", fallback=None),
        "copy":
            config_parser.getboolean(
                "readin", "copy", fallback=None),
        "ignore": [item.strip() for item in str(config_parser.get(
            "readin", "ignore", fallback=None
        )).split(",")],
        "hideuser":
            config_parser.getboolean(
                "readin", "hideuser", fallback=None),
        "gitignore":
            config_parser.getboolean(
                "readin", "gitignore", fallback=None)
    }
    del config_parser


def update_config(config_dict: dict[str, Any], /) -> None:
    for key, value in config_dict.items():
        if value is not None and value != "" and value != () and value != []:
            config[key] = value


def should_ignore(relative_path: str, ignore_patterns: List[str]) -> bool:
    """Verifica se um caminho deve ser ignorado baseado nos padrões."""
    path_parts = relative_path.split(sep)

    for pattern in ignore_patterns:
        pattern = pattern.strip()
        if not pattern or pattern.startswith("#"):
            continue

        pattern = pattern.rstrip("/")
        pattern_parts = pattern.split("/")

        # Verifica correspondência exata ou parcial do caminho
        if len(pattern_parts) == 1:
            # Padrão simples: "arquivo.abc" ou "pasta"
            if path_parts[-1] == pattern_parts[0]:
                return True
        else:
            # Padrão com caminho: "pasta/subpasta" ou "pasta/arquivo.abc"
            if len(path_parts) >= len(pattern_parts):
                if path_parts[-len(pattern_parts):] == pattern_parts:
                    return True

    return False


# loading and updating config >:3
config: dict[str, Any] = deepcopy(DEFAULT_CONFIG)
update_config(file_config)
update_config(args_config)
del file_config


# listing folder
def list_folder(folder_path: LiteralString, level: int = 0,
                ignore: Optional[Union[Tuple[str], List[str]]] = None,
                sh: bool = False, base_path: Union[str, None] = None) -> str:
    if base_path is None:
        base_path = folder_path

    ignore = list(ignore or ())

    # defining some variables
    counting_index: int = 0
    structure: str = ""
    prefix: LiteralString = "│   " * level
    prefix2: LiteralString = ""
    try:
        files: List[str] = listdir(folder_path)
    except PermissionError as err:
        print(f"{type(err).__name__}: Acesso negado: {
            err.filename or err.filename2}")
        ex()
    files.sort(key=lambda f: isfile(join(folder_path, f)))

    # loop
    for name in files:
        if (name.startswith(".") and not sh) or name in ignore:
            continue

        absolute_path: str = join(folder_path, name)
        relative_path: str = relpath(absolute_path, base_path)

        # Verificar extensão
        if name.count(".") > 0:
            split_filename: List[str] = name.split(".")
            if_ignore: bool = False
            for index, sufix_or_basename in enumerate(split_filename):
                if index > 0:
                    sufix_or_basename = "." + sufix_or_basename

                if sufix_or_basename in ignore:
                    if_ignore = True
                    break

            del split_filename
            if if_ignore:
                continue
            del if_ignore

        # Verificar padrões do gitignore
        if should_ignore(relative_path, ignore):
            continue

        if counting_index == len(files) - 1 and \
                level != 0 and isfile(absolute_path):
            prefix2 = "└"
        elif counting_index == 0 and level != 0:
            prefix2 = "┌"
        else:
            prefix2 = "├"

        if isdir(absolute_path):
            structure += f"{prefix}{prefix2}─> {name}/\n"
            structure += list_folder(absolute_path,
                                     level + 1, ignore, sh, base_path)
        else:
            structure += f"{prefix}{prefix2}─> {name}\n"

        counting_index += 1
    return structure


def hufn(initial_path: str) -> str:
    ''' hide user folder name '''
    if not config["hideuser"]:
        return initial_path

    parts = initial_path.split(sep)
    for part in parts:
        if expanduser("~").endswith(part):
            user = part
            break
    else:
        return initial_path

    spoiled_user = user[0] + '*' * (len(user) - 1)
    spoiled_path = initial_path.replace(user, spoiled_user)
    return spoiled_path


# path
if exists(config["path"]):
    absfolder: str = str(join(getcwd(), config["path"]) if
                         exists(join(getcwd(), config["path"]))
                         else config["path"])
else:
    print("Folder not found!")
    ex()

# structure
ignored = list(config["ignore"])  # Cria cópia para não mutar config original
if config["gitignore"]:
    gitignore_path = join(absfolder, ".gitignore")
    if exists(gitignore_path):
        with open(gitignore_path, "r", encoding="UTF-8") as file:
            gitignore = [line.strip() for line in file.readlines()]
            ignored.extend(gitignore)

read_folder: str = (f"Folder\n<{hufn(absfolder)}>\n╭───── // "
                    f"─────╮\n{list_folder(
                        absfolder, ignore=ignored,
                        sh=config["showhidden"])}╰───── // ─────╯")

print(read_folder)

# some prints...
if config["ignore"]:
    print("Ignoring:", end=" ")
    for ignored_names in list(config["ignore"]):
        print(ignored_names, end=" ")
    print()

if config["showhidden"]:
    print("Showing hidden files and folders!")

if config["copy"]:
    if not copy(read_folder):
        print("Copied with sucess!")
