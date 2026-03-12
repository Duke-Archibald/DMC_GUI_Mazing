import os
import pathlib
import pickle
import random
import re
import shutil
from enum import Enum

debug = True

appname = "reddit scrapper"

global test_val
test_val = 0
resourcesCon = ""
html_blacklist = ['[document]', 'noscript', 'header', 'html', 'meta', 'head', 'input', 'script', 'style']

class customOrientation(Enum):
    HORIZONTAL = "Horizontal"
    VERTICAL = "Vertical"


class customVirualPixelName(Enum):
    UNDEFINED = "undefined"
    BACKGROUND = "background"
    DITHER = "dither"
    EDGE = "edge"
    MIRROR = "mirror"
    RANDOM = "random"
    TILE = "tile"
    TRANSPARENT = "transparent"
    MASK = "mask"
    BLACK = "black"
    GRAY = "gray"
    WHITE = "white"
    HORIZONTAL_TILE = "horizontal_tile"
    VERTICAL_TILE = "vertical_tile"
    HORIZONTAL_TILE_EDGE = "horizontal_tile_edge"
    VERTICAL_TILE_EDGE = "vertical_tile_edge"
    CHECKER_TILE = "checker_tile"

class customFileDirDefinition(Enum):
    F = "file"
    D = "directory"
    FD = "file_directory"

class customFileTypeGroup(Enum):
    VIDEO = [".mkv",".mp4",".avi",".mov",".wmv"]
    AUDIO = [".mp3",".flac",".wav"]

def contains_number(s):
    return any(i.isdigit() for i in s)
def generate_enum(enumClass, enumDict):
    """
    Generates python code for an Enum
    """

    enum_template = """
@unique
class {enumClass}(Enum):
{enumBody}
"""
    print(list(enumDict.values())[0] ==str)
    if type(list(enumDict.values())[0]) is str:
        enumBody = '\n'.join([f"    {name} = r'{value}'" for (name, value) in enumDict.items()])
    else:
        enumBody = '\n'.join([f"    {name} = {value}" for (name, value) in enumDict.items()])

    print(enumBody)

    return enum_template.format(enumClass=enumClass, enumBody=enumBody)

def filePathFinder(base_path,pathtype: tuple):
    if pathtype[1] in [customFileDirDefinition.F,customFileDirDefinition.FD]:
        filetype = pathtype[2].value
    path_list = []
    for r,d,f in os.walk(base_path):
        for fileType in filetype:
            if f.endswith(fileType):
                path_list.append(os.path.join(r,f))
    return (path_list)
def fileNameFinder(base_path,pathtype:tuple):
    filetype = []
    if pathtype[1] in [customFileDirDefinition.F, customFileDirDefinition.FD]:
        filetype = pathtype[2].value
    path_list = []
    for r, d, f in os.walk(base_path):
        for fileType in filetype:
            if f.endswith(fileType):
                path_list.append(f)
    return (path_list)

def winsanetize(filename):
    filename = str(filename).replace(",", "''")
    keepCharacters = (' ', '_', '-')
    full = "".join(c for c in str(filename) if c.isalnum() or c in keepCharacters).rstrip()
    full = full[:50]
    return full


def combine_hex_values(col1, col2):
    print(col2, col1)
    d = {col1.replace("#", ""): 1.0, col2.replace("#", ""): 1.0}
    d_items = sorted(d.items())
    tot_weight = sum(d.values())
    red = int(sum([int(k[:2], 16) * v for k, v in d_items]) / tot_weight)
    green = int(sum([int(k[2:4], 16) * v for k, v in d_items]) / tot_weight)
    blue = int(sum([int(k[4:6], 16) * v for k, v in d_items]) / tot_weight)
    zpad = lambda x: x if len(x) == 2 else '0' + x
    return zpad(hex(red)[2:]) + zpad(hex(green)[2:]) + zpad(hex(blue)[2:])


def randomIntList(NA, NB, lenght):
    NumRand = []
    for i in range(0, lenght):
        NumRand.append(random.randint(NA, NB))


def testmatch(match):
    m1 = match.group(1)
    m2 = match.group(2)
    # print(m1,"--",m2)
    punct = "?!…"
    if m2 in punct:
        return f"{m1}"
    else:
        return f"{m1}\n{m2}"

def testReset():
    global test_val
    test_val = 0
def test(where="somewhere"):
    if debug:
        global test_val
        print(f"{where}-{test_val}")
        test_val += 1


def TTS_format(line):
    if toIgnore(line):
        return "toingnore"
    line = toreplace(line)
    # t1 = re.sub(r"(“[^”]*” *)", "\n\\1\n", line)
    t1 = re.sub(r"([“|\"][^”|\"]*[”|\"] *)", "\n\\1\n", line)
    t2 = re.sub(r"(… |\? |: |! )([^?!…])", testmatch, t1)
    t3 = re.sub(r"(…' |\.' |,' )", "\\1\n", t2)
    return t3


def invalid_tag(soup):
    # print("invalid")
    invalid_tags = ['<em>']
    for tag in invalid_tags:
        for match in soup.findAll(tag):
            match.unwrap()
    return soup


def padding(num, pad):
    return str(int(str(num))).zfill(pad)


# def padding(num, pad): str(num).zfill(pad)


def toreplace(toReplace):
    toReplace = toReplace.replace("mr.", "Mr")
    toReplace = toReplace.replace("Mr.", "Mr")
    toReplace = toReplace.replace("miss.", "miss")
    toReplace = toReplace.replace("Miss.", "Miss")
    toReplace = toReplace.replace("mrs.", "mrs")
    toReplace = toReplace.replace("Mrs.", "Mrs")
    toReplace = toReplace.replace(" ms.", " ms")
    toReplace = toReplace.replace(" Ms.", " Ms")
    toReplace = toReplace.replace(" st.", " st")
    toReplace = toReplace.replace(" St.", " St")
    toReplace = toReplace.replace("b*stard", "bastard")
    toReplace = toReplace.replace("b*stards", "bastards")
    toReplace = toReplace.replace("B*stard", "Bastard")
    toReplace = toReplace.replace("B*stards", "Bastards")
    toReplace = toReplace.replace("b*st*rd", "bastard")
    toReplace = toReplace.replace("b*st*rds", "bastards")
    toReplace = toReplace.replace("B*st*rd", "Bastard")
    toReplace = toReplace.replace("B*st*rds", "Bastards")
    toReplace = toReplace.replace("grande", "grand")
    toReplace = toReplace.replace("Grande", "Grand")
    toReplace = toReplace.replace("f**k", "fuck")
    toReplace = toReplace.replace("f*ck", "fuck")
    toReplace = toReplace.replace("fu*k", "fuck")
    toReplace = toReplace.replace("F**k", "Fuck")
    toReplace = toReplace.replace("F*ck", "Fuck")
    toReplace = toReplace.replace("Fu*k", "Fuck")
    toReplace = toReplace.replace("Motherf*cker", "Motherfucker")
    toReplace = toReplace.replace("motherf*cker", "motherfucker")
    toReplace = toReplace.replace("b*tch", "bitch")
    toReplace = toReplace.replace("b*tchs", "bitchs")
    toReplace = toReplace.replace("B*tch", "Bitch")
    toReplace = toReplace.replace("B*tchs", "Bitchs")
    toReplace = toReplace.replace("f**king", "fucking")
    toReplace = toReplace.replace("F**king", "Fucking")
    toReplace = toReplace.replace("sh*t", "shit")
    toReplace = toReplace.replace("Sh*t", "Shit")
    toReplace = toReplace.replace("f*cked", "fucked")
    toReplace = toReplace.replace("F*cked", "Fucked")
    toReplace = toReplace.replace("f*ucking", "fucking")
    toReplace = toReplace.replace("F*ucking", "Fucking")
    toReplace = toReplace.replace("dogsh*t", "dogshit")
    toReplace = toReplace.replace("Dogsh*t", "Dogshit")
    toReplace = toReplace.replace("godd*mmit", "goddammit")
    toReplace = toReplace.replace("Godd*mmit", "Goddammit")
    toReplace = toReplace.replace("a**holes", "assholes")
    toReplace = toReplace.replace("A**holes", "Assholes")
    toReplace = toReplace.replace("a**", "ass")
    toReplace = toReplace.replace("A**", "Ass")
    toReplace = toReplace.replace("ret*rd", "retard")
    toReplace = toReplace.replace("ret*rds", "retards")
    toReplace = toReplace.replace("Ret*rd", "Retard")
    toReplace = toReplace.replace("Ret*rds", "Retards")
    toReplace = toReplace.replace("p*ss", "piss")
    toReplace = toReplace.replace("P*ss", "Piss")
    toReplace = toReplace.replace("bullsh*t", "bullshit")
    toReplace = toReplace.replace("Bullsh*t", "Bullshit")
    toReplace = toReplace.replace("motherf**king", "motherfucking")
    toReplace = toReplace.replace("Motherf**king", "Motherfucking")
    toReplace = toReplace.replace("~", "")
    toReplace = toReplace.replace("foock", "fuck")
    toReplace = toReplace.replace("～", "")
    toReplace = toReplace.replace("◆", "")
    toReplace = toReplace.replace("<p></p>", "")
    toReplace = toReplace.replace("<em>", "")
    toReplace = toReplace.replace("</em>", "")
    # toReplace=toReplace.replace("", "")
    # toReplace=toReplace.replace("", "")
    return toReplace


def toIgnore(p):
    if "Translator:" in str(p):
        return True
    elif "#StayInHome" in str(p):
        return True
    elif ".com" in str(p):
        return True
    elif "Last Chapter" in str(p):
        return True
    elif "Next Chapter" in str(p):
        return True
    elif "#StayInHome" in str(p):
        return True
    elif "Audiobook" in str(p):
        return True
    elif "Novels.pl" in str(p):
        return True
    elif "YouTube Channel" in str(p):
        return True
    elif "Patreon" in str(p):
        return True
    elif "Cookie Policy" in str(p):
        return True
    elif "©" in str(p):
        return True
    elif "DCMA" in str(p):
        return True
    elif "Editor:" in str(p):
        return True
    else:
        return False


def abbrev(string):
    r = re.compile(r"(?:(?<=\s)|^)(?:[a-z]|\d+)", re.I)

    abbreviation = ''.join(r.findall(string))
    return abbreviation


def delete_temp_file(filenameTTS):
    if pathlib.Path(f"temps/{filenameTTS}").exists():
        os.remove(f"temps/{filenameTTS}")


def delete_all_temp_file():
    folder = "./temps"
    for filename in os.listdir(folder):
        file_path = os.path.join(folder, filename)
        try:
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.unlink(file_path)
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path)
        except Exception as e:
            print('Failed to delete %s. Reason: %s' % (file_path, e))


def readpkl(fileN):
    with open(f"temps/{fileN}", "rb") as file:
        out = pickle.load(file)
        print(out)
        for line_num, line_cont in out.items():
            print(f"{line_num}")
            for key in line_cont:
                print(f"\t{key}: {line_cont[key]}")


def cleaning(line):
    t2 = re.sub(r"[“|\"]([^”\"\s?!:]*)[”|\"] *", "'\\1' ", line)
    return t2
