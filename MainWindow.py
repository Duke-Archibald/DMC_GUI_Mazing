import os
import random
from pprint import pprint

import ratio

import colortools as ct
from DukeArchibald.common import test
from PIL import Image, ImageQt
from PyQt6.QtGui import QCloseEvent, QImage, QPixmap
from PyQt6.QtWidgets import QMainWindow

from Resources.DMC_palette import get_DMC_palette
from mazing import Maze, ALGORITHMS

os.system("pyuic6 -o Ui/MainWindowUI.py Ui/MainWindow.ui")
from Ui.MainWindowUI import Ui_MainWindow

class namedMaze(Maze):
    def __init__(self, width=None, height=None):
        self.currentAlgo = None
        if width ==None or height == None:
            width,height = (16, 16)
        super().__init__(width,height)
        # self.dimensions = (width,height)
        self.mazeName = f"{random_pronounceable_word(3, 7)}_x{super().width}_y{super().height}"
        self.heatmap_ratio = (1, 1)
        self.basic_ratio = (1, 1)
        self.colormap_name = 'viridis'
        self.filename = ""
    def buildMaze(self,algo):
        ALGORITHMS[algo](self)
        self.currentAlgo = algo
    def constructFilename(self):
        self.filename = f"{self.mazeName}_{self.currentAlgo}_{super().width}-{super().height}"
        os.makedirs(self.filename,exist_ok=True)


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
    return pixmap,toSave


class CrossStitchMain(QMainWindow):
    def __init__(self, app):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.DMC_colors = get_DMC_palette()

        self.maze = namedMaze()


        self.image = None
        for key,value in ALGORITHMS.items():
            self.ui.cb_algo.addItem(key,value)
        for key,value in ct.COLORMAPS.items():
            self.ui.cb_colors.addItem(key,value)
        self.ui.cb_colors.currentTextChanged.connect(self.generateImages)
        self.ui.cb_algo.currentIndexChanged.connect(self.rebuild)
        # self.ui.sb_size_y.valueChanged.connect(self.rebuild)
        # self.ui.sb_size_x.valueChanged.connect(self.rebuild)
        self.ui.pb_remove_deadend.clicked.connect(self.join)
        self.ui.pb_find_longest.clicked.connect(self.maxim)

        self.entrance_exit_max_coord()
        self.ui.sb_in_coord_y.valueChanged.connect(self.generateImages)
        self.ui.sb_in_coord_x.valueChanged.connect(self.generateImages)
        self.ui.sb_out_coord_y.valueChanged.connect(self.generateImages)
        self.ui.sb_out_coord_x.valueChanged.connect(self.generateImages)



        self.ui.pb_generate_maze.clicked.connect(self.rebuild)
        self.ui.pb_generate_images.clicked.connect(self.generateImages)
        test("init")
        self.rebuild()

    def entrance_exit_max_coord(self):
        self.ui.sb_in_coord_y.setMaximum(self.ui.sb_size_y.value() - 1)
        self.ui.sb_in_coord_x.setMaximum(self.ui.sb_size_x.value() - 1)
        self.ui.sb_out_coord_y.setMaximum(self.ui.sb_size_y.value() - 1)
        self.ui.sb_out_coord_x.setMaximum(self.ui.sb_size_x.value() - 1)

        self.ui.sb_in_coord_y.setValue(self.ui.sb_in_coord_y.maximum() if self.ui.sb_in_coord_y.value() >= self.ui.sb_in_coord_y.maximum() else self.ui.sb_in_coord_y.value())
        self.ui.sb_in_coord_x.setValue(self.ui.sb_in_coord_x.maximum() if self.ui.sb_in_coord_x.value() >= self.ui.sb_in_coord_x.maximum() else self.ui.sb_in_coord_x.value())
        self.ui.sb_out_coord_y.setValue(self.ui.sb_out_coord_y.maximum() if self.ui.sb_out_coord_y.value() >= self.ui.sb_out_coord_y.maximum() else self.ui.sb_out_coord_y.value())
        self.ui.sb_out_coord_x.setValue(self.ui.sb_out_coord_x.maximum() if self.ui.sb_out_coord_x.value() >= self.ui.sb_out_coord_x.maximum() else self.ui.sb_out_coord_x.value())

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
        print("jump", jump)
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

        indices = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]  # 1st item (0), 3rd item (2), last item (-1)

        items_list = list(temperatureRangesDict.items())
        temperatureRangesDict = {k: v for i, (k, v) in enumerate(items_list) if i + 1 in indices}
        pprint(temperatureRangesDict)


    # Open Animation Helper menu
    # def anim(self):
    #     new_maze = animation_helper()
    #     if new_maze is not None:
    #         maze = new_maze
    # Choose method + build new maze
    def build(self):
        self.entrance_exit_max_coord()

        self.maze = namedMaze(self.ui.sb_size_x.value(),self.ui.sb_size_y.value())
        self.maze.buildMaze(self.ui.cb_algo.currentText())

    # Change color palette for image generation
    def color(self):
            self.maze.colormap_name = self.ui.cb_colors.currentText()
    # Set new maze building size
    # Set new maze entrance & exit
    def goal(self):
        self.maze.set_entrance(self.ui.sb_in_coord_x.value(),self.ui.sb_in_coord_y.value())
        self.maze.set_exit(self.ui.sb_out_coord_x.value(),self.ui.sb_out_coord_y.value())

    def img(self):  # Generate image of maze and open externally
        print(self.maze.basic_ratio)
        image = self.maze.generate_image(
            raster=self.maze.generate_raster(
                wall_air_ratio=self.maze.basic_ratio
            )
        )
        pixmap,toSave = getPixmap(image)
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
        pixmap,toSave = getPixmap(image)
        self.ui.il_algo.setPixmap(pixmap)
        return toSave
    # Generate image of maze colored by length of tree branch
    def imgbrc(self):
        self.maze.compute_branchdistances()
        image = self.maze.generate_colorimage(
            gradient_colors=ct.COLORMAPS[self.colormap_name][::-1],
            raster=self.maze.generate_raster(
                show_distances=True,
                decolumnated=False,
                wall_air_ratio=self.maze.basic_ratio
            )
        )
        pixmap, toSave = getPixmap(image)
        return toSave

    # Generate image of maze colored by distances
    def imgdst(self):
        self.maze.compute_distances()
        image = self.maze.generate_colorimage(
            gradient_colors=ct.COLORMAPS[self.colormap_name][::-1],
            raster=self.maze.generate_raster(
                show_distances=True,
                decolumnated=True,
                wall_air_ratio=self.maze.heatmap_ratio
            )
        )
        pixmap,toSave = getPixmap(image)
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
        pixmap,toSave = getPixmap(image)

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
        print("ratio")
        self.basic_ratio = (self.ui.sb_basic_wall_ratio.value(),self.ui.sb_basic_air_ratio.value())
        self.heatmap_ratio = (self.ui.sb_heatmap_wall_ratio.value(),self.ui.sb_heatmap_air_ratio.value())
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
        #print("close")
        super().closeEvent(event)

    def rebuild(self):
        self.build()
        self.generateImages()
    def generateImages(self):
        self.ratio()
        print("arter ratio")
        self.goal()
        print("after goal")
        self.color()
        print("after color")
        img = self.img()
        print("after img")
        self.imgalg()
        self.imgdst()
        self.imgsol()
