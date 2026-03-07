import collections
import json
import os
import random
from pprint import pprint

from PIL import ImageQt

from PyQt6.QtGui import QCloseEvent, QImage, QPixmap
from PyQt6.QtWidgets import QMainWindow

import colortools as ct
from Resources.DMC_palette import get_DMC_palette
from mazing import Maze, ALGORITHMS

os.system("pyuic6 -o Ui/MainWindowUI.py Ui/MainWindow.ui")
from Ui.MainWindowUI import Ui_MainWindow
_INFINITY = float('inf')

def interpolate(colors, param, rnd=True):
    """Interpolate a color within a color map using some parameter.

    Args:
        colors (list(tuple(float,float,float))): Color tuples in a same
            (arbitrary) space.
        param (float): A linear interpolation parameter 0 <= param <= 1
            used for interpolation (default is 0.5).
        rnd (bool): Whether to round channel values, for RGB purposes
            (default is True).

    Returns:
        tuple(float,float,float): Interpolated color.
    """
    if not (0 <= param <= 1):
        raise ValueError(f"interpolation parameter must be 0 <= param <= 1: {param}")
    if param == 1.0:
        return colors[-1]
    # Find segment in the color map within which to actually interpolate
    sectors = len(colors)  # 3
    segmentlength = 1 / sectors
    # sector = int(param // segmentlength)
    sector = int(param // segmentlength) if int(param // segmentlength) != sectors else sectors - 1
    # Interpolate between closest two colors
    # sectorparam = param % segmentlength / segmentlength
    # color_interpolated = mix(colors[sector], colors[sector+1], rnd)
    # print(colors,color_interpolated)
    return colors[sector]


def mix(color0, color1, param=0.5, rnd=True):
    """Mix two color tuples evenly or with an optional weight parameter.

    Args:
        color0, color1 (tuple(float,float,float)): Color tuples in a same
            (arbitrary) space.
        param (float): A linear interpolation parameter 0 <= param <= 1
            used for mixing (default is 0.5).
        rnd (bool): Whether to round channel values, for RGB purposes
            (default is True).

    Returns:
        tuple(float,float,float): Mixed color.
    """
    if not (0 <= param <= 1):
        raise ValueError(f"interpolation parameter must be 0 <= param <= 1: {param}")
    if rnd:
        color_mixed = (
            round((1 - param) * color0[0] + param * color1[0]),
            round((1 - param) * color0[1] + param * color1[1]),
            round((1 - param) * color0[2] + param * color1[2]),
        )
    else:
        color_mixed = (
            (1 - param) * color0[0] + param * color1[0],
            (1 - param) * color0[1] + param * color1[1],
            (1 - param) * color0[2] + param * color1[2],
        )
    # color_mixed = tuple(((1-param) * ch0 + param * ch1) for ch0,ch1 in zip(color0,color1))
    # if rnd:
    # color_mixed = tuple(round(ch) for ch in color_mixed)
    return color_mixed


def generateGradiant(baseGradiant, peak,mixing,DMC_colors,ui):
    newGradiant = []
    print(baseGradiant)
    DMC_codes = []
    pairs = [(i, mixing - i) for i in range(mixing + 1)]
    print("pair befor pop",pairs)
    pairs.pop()
    # print(pairs)
    for x in range(0, len(baseGradiant)):
        newGradiant.append(baseGradiant[x])
        if x + 1 != len(baseGradiant):
            for i,j in pairs:
                newGradiant.append(mix(baseGradiant[x], baseGradiant[x + 1],param=(i+1)/(mixing+1)))
    return newGradiant,pairs


def process_rgb_list(rgb_list, code_dict, ui):
    """
    Fixed division by zero + perfect symmetric flipping
    """
    results = []
    mixing_mult = ui.sb_mixing_mult.value()
    thread_count = ui.sb_thread_count.value()

    i = 0
    while i < len(rgb_list):
        rgb = rgb_list[i]

        # Check if current RGB has a code
        found_code = None
        for code, data in code_dict.items():
            if data["RGB"] == rgb:
                found_code = code
                break

        if found_code:
            results.append(f"code: {found_code}")

            # Find next code
            next_pos = i + 1
            next_code = None
            while next_pos < len(rgb_list):
                next_rgb = rgb_list[next_pos]
                for code, data in code_dict.items():
                    if data["RGB"] == next_rgb:
                        next_code = code
                        break
                if next_code:
                    break
                next_pos += 1

            if next_code:
                # **FIXED: Handle mixing_mult=1 case**
                for p in range(mixing_mult):
                    dist_end = mixing_mult - 1 - p

                    if mixing_mult == 1:
                        # Special case: even split
                        pair_prev = thread_count // 2
                        pair_next = thread_count - pair_prev
                    else:
                        # Normal case: symmetric flip
                        pair_prev = (thread_count * dist_end) // (mixing_mult - 1)
                        pair_next = thread_count - pair_prev

                    results.append(f"{found_code} x {pair_prev}, {next_code} x {pair_next}")

        i += 1

    return "\n".join(results)


class namedMaze(Maze):
    def __init__(self, width=None, height=None):
        self.currentAlgo = None
        if width is None or height is None:
            width, height = (16, 16)
        super().__init__(width, height)
        # self.dimensions = (width,height)
        self.mazeName = f"{random_pronounceable_word(3, 7)}_x{super().width}_y{super().height}"
        self.heatmap_ratio = (1, 1)
        self.basic_ratio = (1, 1)
        self.colormap_name = 'viridis'
        self.filename = ""

    def buildMaze(self, algo):
        ALGORITHMS[algo](self)
        self.currentAlgo = algo


    def constructFilename(self):
        self.filename = f"{self.mazeName}_{self.currentAlgo}_{super().width}-{super().height}"
        os.makedirs(self.filename, exist_ok=True)
    def compute_distances(self, start_coord=None,fromSolution = False):
        """Reset and compute all node distances within maze.

        Args:
            start_coord (int,int): Starting coordinates with
                0<=x<width && 0<=y<height (default is (0,0))
        """
        if fromSolution:
            for node in self.nodes():
                node._distance = _INFINITY
            self._breadth_first_search(start=None, fromSolution=True)
        else:
            if start_coord is None:
                start = self.entrance
            else:
                start = self.node_at(*start_coord)
            for node in self.nodes():
                node._distance = _INFINITY
            self._breadth_first_search(start)
            return
    def _breadth_first_search(self, start, scanr=lambda _:None,fromSolution = False):
        """Start a breadth first search at some node in the maze.

        BFS won't start if start doesn't have infinite `distance`.
        Otherwise BFS will set the start distance to 0 and then look for
        unvisited nodes (distance infinity) until no more are found as usual.

        Args:
            start (Node): Node to start at.
            scanr (callable(Node)): Arbitrary function that gets called on every
                node exactly once (default: lambda _: None)
        """
        if fromSolution:
            # print("overridden")
            queue = collections.deque(maxlen=3*max(self.width,self.height))
            # print(self.solution)
            for startMultiple in self.solution:
                # print(startMultiple)
                # if startMultiple.distance < _INFINITY:
                #     return
                queue.append(startMultiple)
                startMultiple._distance = 0
                scanr(startMultiple)
            while queue:
                current = queue.popleft()
                neighbors = list(self.connected_to(current))
                for neighbor in neighbors:
                    if neighbor.distance == _INFINITY:
                        queue.append(neighbor)
                        neighbor._distance = current.distance + 1
                        scanr(neighbor)

            return
        else:
            # print("normal")
            super()._breadth_first_search(start,scanr)

    def generate_colorimage(self, gradient_colors=None, raster=None, dmc=False,mixing=1,DMC_colors=None,ui=None):
        """Generate an Image object showing the maze and its node distances.

        Args:
            gradient_colors (list(tuple(int,int,int))): RGB integer color tuple
                list for the node distance gradient pixel colors
                (default is ct.COLORMAPS['viridis']).
            raster (list(list(bool))): Custom raster map to be rendered
                (default is self.generate_raster(show_distances=True)).
            :param ui:
            :param gradient_colors:
            :param raster:
            :param dmc:
            :param mixing:
            :param DMC_colors:

        Returns:
            PIL.Image: Image object with additional `filename` attribute.
        """
        if not dmc:
            return super().generate_colorimage(gradient_colors,raster)
        else:
            if raster is None:
                raster = self.generate_raster(show_distances=True)
            # color conversion
            wall_color = ct.BLACK
            unreachable_color = ct.DARK_GRAY
            if gradient_colors is None:
                gradient_colors = ct.COLORMAPS['viridis'][::-1]

            peak = max(val for row in raster for val in row) or 1

            newGradiant,pairs = generateGradiant(gradient_colors, peak,mixing,DMC_colors,ui)


            thread_count = ui.sb_thread_count.value()
            # print(newGradiant)
            newGradiantDisplay = [list(RGB)for RGB in newGradiant]
            # print(newGradiantDisplay)

            # infoText = process_rgb_list(newGradiantDisplay, DMC_colors, ui)
            # print(infoText)
            # ui.l_mixing_info.setText(infoText)
            air_color = lambda value: interpolate(newGradiant, param=value / peak)
            value_to_color = lambda value: wall_color if value == (-1) else unreachable_color if value == (
                -2) else air_color(value)
            # Convert to image
            image = Maze._raster_to_image(raster, value_to_color)
            image.filename = f"{self.name()}_colormap_{self._stamp()}.png"
            return image


def random_pronounceable_word(min_syll=1, max_syll=3):
    consonants = "bcdfghjklmnpqrstvwxyz"
    vowels = "aeiou"
    syllables = random.randint(min_syll, max_syll)
    word = ""
    for _ in range(syllables):
        word += random.choice(consonants) + random.choice(vowels)
    return word.capitalize()


def getPixmap(image):
    img_bytes = image.tobytes("raw", "RGB")
    width, height = image.size
    qimg = QImage(img_bytes, width, height, width * 3, QImage.Format.Format_RGB888)
    # qimg = qimg.copy()  # force Qt to own its own buffer
    pixmap = QPixmap.fromImage(qimg)
    toSave = ImageQt.fromqimage(pixmap.toImage())
    return pixmap, toSave
def get_key_from_rgb(color_dict, target_rgb):
    """
    Returns the main key for exact RGB match, or None if not found.

    Args:
        color_dict: Dict like {"01": {"RGB": [227, 227, 230], ...}}
        target_rgb: List like [227, 227, 230]

    Returns:
        str: Main key (e.g., "01") or None
    """
    for key, data in color_dict.items():
        if data["RGB"] == target_rgb:
            return int(key)
    return 0

class CrossStitchMain(QMainWindow):
    def __init__(self, app):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        with open("Dictionaries/DMC_Colors.json", "r") as f:
            self.DMC_colors = json.load(f)

        self.maze = namedMaze()
        self.create_range()
        self.image = None
        self.addColormapFromDMCCodes("testing",[777,208,796,700,907])
        for key, value in ALGORITHMS.items():
            self.ui.cb_algo.addItem(key, value)
        for key, value in ct.COLORMAPS.items():
            self.ui.cb_colors.addItem(key, value)
        self.ui.cb_colors.currentTextChanged.connect(self.generateImages)
        self.ui.cb_algo.currentIndexChanged.connect(self.rebuild)
        self.ui.sb_mixing_mult.valueChanged.connect(self.generateImages)
        # self.ui.sb_size_y.valueChanged.connect(self.rebuild)
        # self.ui.sb_size_x.valueChanged.connect(self.rebuild)
        self.ui.pb_remove_deadend.clicked.connect(self.join)
        self.ui.pb_find_longest.clicked.connect(self.maxim)
        self.ui.cb_is_DMC.toggled.connect(self.DMCToggle)
        self.ui.cb_from_solution.toggled.connect(self.fromSolutionToggle)
        self.isDMC = self.ui.cb_is_DMC.isChecked()
        self.fromSolution = self.ui.cb_from_solution.isChecked()

        self.entrance_exit_max_coord()
        self.ui.sb_in_coord_y.valueChanged.connect(self.generateImages)
        self.ui.sb_in_coord_x.valueChanged.connect(self.generateImages)
        self.ui.sb_out_coord_y.valueChanged.connect(self.generateImages)
        self.ui.sb_out_coord_x.valueChanged.connect(self.generateImages)
        self.ui.sb_thread_count.valueChanged.connect(self.generateImages)

        self.ui.pb_generate_maze.clicked.connect(self.rebuild)
        self.ui.pb_generate_images.clicked.connect(self.generateImages)
        self.rebuild()

    def entrance_exit_max_coord(self):
        self.ui.sb_in_coord_y.setMaximum(self.ui.sb_size_y.value() - 1)
        self.ui.sb_in_coord_x.setMaximum(self.ui.sb_size_x.value() - 1)
        self.ui.sb_out_coord_y.setMaximum(self.ui.sb_size_y.value() - 1)
        self.ui.sb_out_coord_x.setMaximum(self.ui.sb_size_x.value() - 1)

        self.ui.sb_in_coord_y.setValue(
            self.ui.sb_in_coord_y.maximum() if self.ui.sb_in_coord_y.value() >= self.ui.sb_in_coord_y.maximum() else self.ui.sb_in_coord_y.value())
        self.ui.sb_in_coord_x.setValue(
            self.ui.sb_in_coord_x.maximum() if self.ui.sb_in_coord_x.value() >= self.ui.sb_in_coord_x.maximum() else self.ui.sb_in_coord_x.value())
        self.ui.sb_out_coord_y.setValue(
            self.ui.sb_out_coord_y.maximum() if self.ui.sb_out_coord_y.value() >= self.ui.sb_out_coord_y.maximum() else self.ui.sb_out_coord_y.value())
        self.ui.sb_out_coord_x.setValue(
            self.ui.sb_out_coord_x.maximum() if self.ui.sb_out_coord_x.value() >= self.ui.sb_out_coord_x.maximum() else self.ui.sb_out_coord_x.value())

    def create_range(self):
        rangesName = ["01_Burning", "02_Warmest", "03_Warmer", "04_Warm", "05_Cozy", "06_Undecided", "07_Chilly",
                      "08_Cold",
                      "09_Colder", "10_Coldest", "11_Freezing"]

        rangesTemperatures = []

        high_temp = 30 - 5
        low_temp = -20 + 1

        # Calculate jump automatically (integer)
        num_ranges = len(rangesName)
        total_span = high_temp - low_temp
        jump = round(total_span / (num_ranges - 1))
        # jump = jump-1

        maxT = 500
        minT = -100

        current_position = high_temp

        for x, name in enumerate(rangesName):
            if x == 0:
                # First range: high_temp to maxT
                rangesTemperatures.append((current_position, maxT))
            elif x == num_ranges - 1:
                # Last range: minT to low_temp
                rangesTemperatures.append((minT, current_position - 1))
            else:
                # Middle ranges: start where previous logically ends -1, span jump degrees
                start_temp = current_position - 1
                end_temp = current_position - jump
                rangesTemperatures.append((end_temp, start_temp))
                current_position -= jump

        rangesColors = []
        rangesColors.append([817, 666, 3705, 957])
        rangesColors.append([600, 602, 603, 605])
        rangesColors.append([900, 608, 722, 3824])
        rangesColors.append([972, 725, 444, 745])
        rangesColors.append([831, 732, 733, 734])
        rangesColors.append([905, 580, 166, 3819])
        rangesColors.append([890, 909, 911, 913])
        rangesColors.append([3847, 943, 993, 966])
        rangesColors.append([796, 3760, 3766, 3841])
        rangesColors.append([995, 3844, 3845, 3846])
        rangesColors.append([550, 35, 718, 153])

        temperatureRangesDict = {}

        for x in range(len(rangesName)):
            temperatureRangesDict[rangesName[x]] = {"temperature": rangesTemperatures[x], "color": rangesColors[x]}

        indices = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]

        items_list = list(temperatureRangesDict.items())
        temperatureRangesDict = {k: v for i, (k, v) in enumerate(items_list) if i + 1 in indices}

        for name, info in temperatureRangesDict.items():
            for name2,info2 in info.items():
                if name2 == "color":
                    self.addColormapFromDMCCodes(name,info2)


    def addColormapFromDMCCodes(self,name,codelist):
        rgbRange = []
        for code in codelist:
            rgbRange.append(tuple(self.DMC_colors[str(code)]['RGB']))
        ct.COLORMAPS[name] = rgbRange
    # Open Animation Helper menu
    # def anim(self):
    #     new_maze = animation_helper()
    #     if new_maze is not None:
    #         maze = new_maze
    # Choose method + build new maze
    def build(self):
        self.entrance_exit_max_coord()

        self.maze = namedMaze(self.ui.sb_size_x.value(), self.ui.sb_size_y.value())
        self.maze.buildMaze(self.ui.cb_algo.currentText())


    # Change color palette for image generation
    def color(self):
        self.maze.colormap_name = self.ui.cb_colors.currentText()

    # Set new maze building size
    # Set new maze entrance & exit
    def goal(self):
        self.maze.set_entrance(self.ui.sb_in_coord_x.value(), self.ui.sb_in_coord_y.value())
        self.maze.set_exit(self.ui.sb_out_coord_x.value(), self.ui.sb_out_coord_y.value())

    def img(self):  # Generate image of maze

        image = self.maze.generate_image(
            raster=self.maze.generate_raster(
                wall_air_ratio=self.maze.basic_ratio
            )
        )
        pixmap, toSave = getPixmap(image)
        self.ui.il_maze.setPixmap(pixmap)

        return toSave

    # Generate image of maze colored by algorithm used
    def imgalg(self):
        image = self.maze.generate_algorithmimage(
            raster=self.maze.generate_raster(
                show_algorithms=True,
                decolumnated=True,
                wall_air_ratio=self.maze.basic_ratio
            )
        )
        pixmap, toSave = getPixmap(image)
        self.ui.il_algo.setPixmap(pixmap)
        return toSave

    # Generate image of maze colored by length of tree branch
    def imgbrc(self):
        pass
    # todo copy imgdst when done

    # Generate image of maze colored by distances
    def imgdst(self, invert=False):
        if invert:
            colormap = ct.COLORMAPS[self.maze.colormap_name][::-1]
        else:
            colormap = ct.COLORMAPS[self.maze.colormap_name]

        image = self.maze.generate_colorimage(
            dmc=self.isDMC,
            DMC_colors=self.DMC_colors,
            mixing=self.ui.sb_mixing_mult.value(),
            gradient_colors=colormap,
            ui=self.ui,
            raster=self.maze.generate_raster(
                show_distances=True,
                decolumnated=True,
                wall_air_ratio=self.maze.heatmap_ratio
            )
        )
        pixmap, toSave = getPixmap(image)
        if invert:
            self.ui.il_heatmap_reversed.setPixmap(pixmap)
        else:
            self.ui.il_heatmap.setPixmap(pixmap)
        return toSave

    # Generate image of current maze with solution
    def imgsol(self):
        self.maze.compute_solution()
        image = self.maze.generate_solutionimage(
            raster=self.maze.generate_raster(
                show_solution=True,
                wall_air_ratio=self.maze.basic_ratio
            )
        )
        pixmap, toSave = getPixmap(image)

        self.ui.il_solution.setPixmap(pixmap)
        return toSave

    # Manually load maze from input string
    # def input(self):
    # new_maze = maybe_load_new_maze()
    # if new_maze is not None:
    # maze = new_maze
    # Make maze braided
    def join(self):
        self.maze.make_braided()
        self.generateImages()

    # Load maze from temporary storage file
    def load(self):
        try:
            with open(MAZE_STORAGE_FILE, 'r') as file:
                string = timed_titled("reading file", file.read)()
            data = timed_titled("evaluating string", eval)(string)
            maze = timed_titled("loading maze", Maze.from_repr)(data)
            # with open(maze_storage_file,'rb') as file:
            # maze = pickle.load(file)
            preview(maze)
        except Exception as e:
            print(f"[could not load maze: {e}]")

    # Find and set longest path in maze as goal
    def maxim(self):
        len_longest_path = self.maze.compute_longest_path()
        self.ui.sb_out_coord_x.setValue(self.maze.exit.coordinates[0])
        self.ui.sb_out_coord_y.setValue(self.maze.exit.coordinates[1])
        self.ui.sb_in_coord_x.setValue(self.maze.entrance.coordinates[0])
        self.ui.sb_in_coord_y.setValue(self.maze.entrance.coordinates[1])
        self.generateImages()

    # Set new wall-to-air ratio for image generation
    def ratio(self):
        self.maze.basic_ratio = (self.ui.sb_basic_wall_ratio.value(), self.ui.sb_basic_air_ratio.value())
        self.maze.heatmap_ratio = (self.ui.sb_heatmap_wall_ratio.value(), self.ui.sb_heatmap_air_ratio.value())

    # Save last generated image as png
    def save(self):
        if image is None:
            print("Please generate at least one image first (-> `help`)")
        else:
            makedirs(IMAGE_DIRECTORY, exist_ok=True)
            timed_titled(f"saving {image.filename}", image.save)(
                f"{IMAGE_DIRECTORY}/{image.filename}"
            )

    # Store maze to temporary storage file
    def store(self):
        with open(MAZE_STORAGE_FILE, 'w') as file:
            data = timed_titled("generating string", repr)(maze)
            timed_titled("storing file", file.write)(data)
        # with open(MAZE_STORAGE_FILE,'wb') as file:
        # pickle.dump(maze, file, pickle.HIGHEST_PROTOCOL)

    # billion dollar mistake

    def closeEvent(self, event: QCloseEvent):
        # self.saveSetting()
        # print("close")
        super().closeEvent(event)

    def rebuild(self):
        self.build()
        self.generateImages()


    def generateImages(self):
        self.ratio()

        self.goal()

        self.color()
        # self.maze.compute_solution()

        imgsol = self.imgsol()
        img = self.img()
        imgalg = self.imgalg()
        self.maze.compute_distances(fromSolution=self.ui.cb_from_solution.isChecked())
        imgdst = self.imgdst(False)
        imgdstinv = self.imgdst(True)
        self.setWindowTitle(f"{self.maze.mazeName}-{self.maze.currentAlgo}-{self.maze.colormap_name}{'-DMC' if self.isDMC else ''}")

    def DMCToggle(self):
        self.isDMC = self.ui.cb_is_DMC.isChecked()
        self.generateImages()

    def fromSolutionToggle(self):
        self.fromSolution = self.ui.cb_from_solution.isChecked()
        self.generateImages()
