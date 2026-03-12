import collections
import json
import os
import random
from math import floor
from pprint import pprint

import names
from PIL import ImageQt, Image, ImageFont, ImageDraw
from PyQt5.QtCore import QRegExp
from PyQt6.QtCore import Qt

from PyQt6.QtGui import QCloseEvent, QImage, QPixmap
from PyQt6.QtWidgets import QMainWindow, QFileDialog, QLabel
from cffi.cffi_opcode import PRIM_INT16

import colortools as ct
from Resources.DMC_palette import get_DMC_palette
from Resources.DukeArchibald.common import test, testReset
from mazing import Maze, ALGORITHMS

os.system("pyuic6 -o Ui/MainWindowUI.py Ui/MainWindow.ui")
from Ui.MainWindowUI import Ui_MainWindow
_INFINITY = float('inf')

def interpolate(colors,width,height, param, rnd=True):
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
    z= random.randrange(1,sectors+1)
    sector = bounded_step(sector,sectors-1,z,width,height,.5)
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

def generateNewGradiant(baseGradiant, peak, mixing, DMC_colors, ui):
    print("new")
    ordered_result = []
    pairs = [(i, mixing - i) for i in range(mixing + 1)]
    pairs.pop()

    # Map RGB → DMC
    base_dmc_map = {}
    for rgb in baseGradiant:
        for code, data in DMC_colors.items():
            if tuple(data["RGB"]) == rgb:
                base_dmc_map[tuple(rgb)] = code
                break

    # Build EXACT sequence you want
    n = len(baseGradiant)
    for x in range(n):
        rgb = baseGradiant[x]
        code = base_dmc_map[tuple(rgb)]

        # Base color first
        ordered_result.append((code, rgb))

        # Then mixes to next
        next_idx = (x + 1) % n
        rgb2 = baseGradiant[next_idx]
        code2 = base_dmc_map[tuple(rgb2)]

        for i, j in pairs:
            mixed_rgb = mix(rgb, rgb2, param=(i + 1) / (mixing + 1))
            mixed_key = f"{code}_{code2}"
            ordered_result.append((mixed_key, mixed_rgb))

    return ordered_result, pairs

def generateGradiant(baseGradiant, peak,mixing,DMC_colors,ui):
    print("classic")
    newGradiant = []
    # print(baseGradiant)
    DMC_codes = []
    pairs = [(i, mixing - i) for i in range(mixing + 1)]
    # print("pair befor pop",pairs)
    pairs.pop()
    # print(pairs)
    for x in range(0, len(baseGradiant)):
        newGradiant.append((None,baseGradiant[x]))
        if x + 1 != len(baseGradiant):
            for i,j in pairs:
                newGradiant.append((None,mix(baseGradiant[x], baseGradiant[x + 1],param=(i+1)/(mixing+1))))
    return newGradiant,pairs


def find_dmc_by_rgb(rgb_tuple, DMC_colors):
    """Helper function to find closest DMC code by RGB (you may need to implement RGB distance logic)"""
    # Simple implementation - find DMC with exact RGB match or closest
    for code, data in DMC_colors.items():
        if data["RGB"] == list(rgb_tuple):
            return code
    # If no exact match, you'd implement nearest neighbor search here
    # For now, return None or implement Euclidean distance search
    return "unknown"


def bounded_step(y: int, x: int,z,width,height, up_prob: float = 0.5) -> int:
    """
    Randomly add +1 or -1 to y (with custom probabilities).

    Args:
        y: Current value (0 <= y <= x)
        x: Upper bound
        up_prob: Probability of +1 (0-1); rest is -1 prob
    """
    delta = random.randrange(z*2)*.5
    orig_y = y
    direction = random.choices(['up', 'down'], weights=[up_prob, 1 - up_prob], k=1)[0]
    if y +delta > y+.5:
        return int(y)
    if y -delta < y-.5:
        return int(y)
    if direction == 'up':
        y += delta
        if y > x:
            y = orig_y - 1
    else:
        y -= delta
        if y < 0:
            y = orig_y + 1
    return int(y)
def bounded_random_step(y: int, x: int, maximum:int, division:int, width, height, up_prob: float = 0.5) -> int:
    """
    Add/subtract random amount from range(x) to y, clamp to [0,x].

    Args:
        y: Current value (0 <= y <= x)
        x: Upper bound and range size
        up_prob: Probability of adding (vs subtracting)
        :param up_prob:

    """
    # print(division, maximum)
    perDivision = maximum / (division)
    # print(perDivision)

    index = floor(y / perDivision)
    # print(division,perDivision,index)
    if y < 0:
        # print("wall")
        return y
    if width <= x or height <=x:
        x = min(width,height)-1

    orig_y = y
    delta = random.randrange(x)  # random int [0, x-1]
    if floor((y + delta) / division) != index:
        # print("out of section")
        return y

    if floor((y - delta) / division) != index:
        # print("out of section")
        return y

    direction = random.choices(['up', 'down'], weights=[up_prob, 1 - up_prob], k=1)[0]

    if direction == 'up':
        y += delta
        if y > x:
            y = x  # clamp upper
    else:
        y -= delta
        if y < 0:
            y = 0  # clamp lower
    # print("fuzzy")
    return y
def noisy_ratio(x, y, rel_noise=0.1):
    if y == 0:
        raise ZeroDivisionError("y must be nonzero")
    r = x / y                     # base ratio (can be outside [0,1])
    r = max(0.0, min(1.0, r))     # clamp to [0,1]
    eps = rel_noise * r           # noise scale relative to value
    noisy = r + random.uniform(-eps, eps)
    return max(0.0, min(1.0, noisy))

def process_rgb_list(rgb_list, code_dict, ui):
    """
    Fixed division by zero + perfect symmetric flipping
    """
    print("teta")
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
    def __init__(self, width=None, height=None, mazeName = None):
        self.DMCCodeMaze = None
        self.filenameRoot = None
        self.filenameStandard = None
        self.filenameBase = None
        self.filenameHeatMap = None
        self.mazeName = mazeName
        self.currentAlgo = None
        test("init b if")
        if width is None or height is None:
            width, height = (16, 16)
        test("init a if")
        test(f"init b super{width,height}")
        super().__init__(width, height)
        test("init a super")
        # self.dimensions = (width,height)
        self.heatmap_ratio = (1, 1)
        self.basic_ratio = (1, 1)
        self.colormap_name = 'viridis'
        test("init b seed")
        random.seed(self.mazeName if self.mazeName is not None else 1)
        test("init a seed")


    def buildMaze(self, algo):
        ALGORITHMS[algo](self)
        self.currentAlgo = algo
    def newMazeName(self):
        self.mazeName = names.get_first_name(gender='female')

    def makeGrid(self,grid_data):
        print(grid_data[0][0][0])
        if grid_data[0][0][0] is None:
            return
        # COMPUTE GRID DIMENSIONS FROM DATA
        rows = len(grid_data)
        cols = len(grid_data[0]) if rows > 0 else 0
        print(f"Computed grid dimensions: {rows} rows x {cols} cols")

        # Load font
        try:
            font = ImageFont.truetype("Resources/Minecraftia.ttf", 8)
        except:
            font = ImageFont.load_default()

        # Create temp image and draw for bbox calculations
        temp_image = Image.new('RGB', (1, 1), color=(255, 255, 255))
        draw_temp = ImageDraw.Draw(temp_image)

        # Calculate multiline bbox for cell sizing
        bbox_multi = draw_temp.multiline_textbbox((0, 0), "XXXXX\nXXXXX", font=font, spacing=-6, align='center')
        multi_width = int(bbox_multi[2] - bbox_multi[0])
        multi_height = int(bbox_multi[3] - bbox_multi[1])

        # Cell size based on multiline text dimensions (make square)
        cell_size = max(multi_width, multi_height)

        # Image dimensions from computed grid dimensions
        img_width = int(cols * cell_size)
        img_height = int(rows * cell_size)

        # Create main image
        image = Image.new('RGB', (img_width, img_height), color=(255, 255, 255))
        draw = ImageDraw.Draw(image)

        # Luminance calculation for text color
        def get_text_color(bg_color):
            r, g, b = [c / 255.0 for c in bg_color]
            luminance = 0.299 * r + 0.587 * g + 0.114 * b
            return (0, 0, 0) if luminance > 0.5 else (255, 255, 255)

        # Draw cells with text and background
        for row_idx, row in enumerate(grid_data):
            for col_idx, (text, bg_color) in enumerate(row):
                x0 = int(col_idx * cell_size)
                y0 = int(row_idx * cell_size)
                x1 = int(x0 + cell_size)
                y1 = int(y0 + cell_size)

                # Fill cell background
                draw.rectangle([x0, y0, x1, y1], fill=bg_color)

                # Text color based on luminance
                text_color = get_text_color(bg_color)

                # For multi-line text (contains '_'): convert to multiline format
                if '_' in text:
                    multiline_text = text.replace('_', '\n')
                    bbox = draw.multiline_textbbox((0, 0), multiline_text, font=font, spacing=-6, align='center')
                else:
                    bbox = draw.textbbox((0, 0), text, font=font)

                text_w = int(bbox[2] - bbox[0])
                text_h = int(bbox[3] - bbox[1])
                tx = int(x0 + (cell_size - text_w) // 2)
                ty = int(y0 + (cell_size - text_h) // 2)

                # Draw text using appropriate method
                if '_' in text:
                    draw.multiline_text((tx, ty), multiline_text, fill=text_color, font=font, spacing=-6,
                                        align='center')
                else:
                    draw.text((tx, ty), text, fill=text_color, font=font)

        # Draw grid lines (1px gray)
        gray = (128, 128, 128)
        for i in range(rows + 1):
            y = int(i * cell_size)
            draw.line([(0, y), (img_width, y)], fill=gray, width=1)
        for j in range(cols + 1):
            x = int(j * cell_size)
            draw.line([(x, 0), (x, img_height)], fill=gray, width=1)

        # Red lines every 5 cells
        for col_idx in range(0, cols + 1, 5):
            x = int(col_idx * cell_size)
            draw.line([(x, 0), (x, img_height)], fill=(255, 0, 0), width=1)
        for row_idx in range(0, rows + 1, 5):
            y = int(row_idx * cell_size)
            draw.line([(0, y), (img_width, y)], fill=(255, 0, 0), width=1)

        # Thick black lines every 10 cells
        for col_idx in range(0, cols + 1, 10):
            x = int(col_idx * cell_size)
            draw.line([(x, 0), (x, img_height)], fill=(0, 0, 0), width=3)
        for row_idx in range(0, rows + 1, 10):
            y = int(row_idx * cell_size)
            draw.line([(0, y), (img_width, y)], fill=(0, 0, 0), width=3)

        # Save the image
        return image


    def constructFilename(self,isDMC,fromSolution,maze):
        # print(maze.mazeName)
        self.filenameRoot = (f"Mazes/"
                             f"{self.mazeName}/")
        self.filenameBase = (f"{self.filenameRoot}"
                             f"{self.currentAlgo}/")
        self.filenameStandard = f"standard/wall_air_ratio{maze.basic_ratio}/"
        self.filenameHeatMap = (f"heatMap/wall_air_ratio{maze.heatmap_ratio}/{self.colormap_name}/x{super().width}y{super().height}"
                                f"{'/DMC' if isDMC else ''}"
                                f"{'/From_Solution' if fromSolution else ''}/")
        os.makedirs(f"{self.filenameBase}{self.filenameHeatMap}", exist_ok=True)
    def compute_distances(self, start_coord=None,fromSolution = False):
        """Reset and compute all node distances within maze.

        Args:
            start_coord (int,int): Starting coordinates with
                0<=x<width && 0<=y<height (default is (0,0))
                :param fromSolution:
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
            queue = collections.deque()
            # print(self.solution)
            for startMultiple in self.solution:
                # print(startMultiple)
                if startMultiple.distance < _INFINITY:
                    continue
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
    def raster_to_image(self,raster, value_to_color,gradiant,peak):
        """Convert a raster into a PIL Image object using a conversion function.

        Args:
            raster (list(list(int))): 2D 'map'.
            value_to_color (callable(int) -> tuple(int,int,int)): a function to
                convert raster values to RGB integer tuples.

        Returns:
            PIL.Image: Image object.
        """
        codeRaster = []
        image = Image.new('RGB', (len(raster[0]),len(raster)))

        image.putdata([value_to_color(value)[1] for row in raster for value in row])
        self.DMCCodeMaze = [[value_to_color(value) for value in row] for row in raster]
        return image

    def newInterpolate(self,gradiant, distanceValue, maxDistanceValue, up_prob: float = 0.5):
        # print("distance value",distanceValue)

        sectors = len(gradiant)
        delta = random.randint(0, 10)
        position = int((distanceValue / maxDistanceValue) // (1 / sectors))
        position = position if position != sectors else 0
        seg_len = maxDistanceValue / len(gradiant)
        seg_distance_start = seg_len * position
        # direction = random.choices(['up', 'down'], weights=[up_prob, 1 - up_prob], k=1)[0]
        # if direction == "up":
        #     position = position+1
        # if direction == "down":
        #     position = position-1

        if seg_len * (position - 1) < distanceValue - delta < seg_len * position:
            position = max(0, position - 1)
        elif seg_len * position < distanceValue + delta < seg_len * (position + 1):
            position = min(len(gradiant) - 1, position + 1)
        return gradiant[position]

    import random

    def newNewInterpolate(self, gradient, distanceValue, maxDistanceValue, up_prob: float = 0.5):
        sectors = len(gradient)
        delta = random.randint(0, 10)
        position = int((distanceValue / maxDistanceValue) // (1 / sectors))
        position = position if position != sectors else 0
        seg_len = maxDistanceValue / len(gradient)

        # Compute normalized position within segment (0=start, 1=end)
        rel_pos = (distanceValue - position * seg_len) / seg_len

        # Bias for each boundary: stronger near respective edge
        lower_bias = 1 - rel_pos  # 1.0 at segment start, 0 at end
        upper_bias = rel_pos  # 0 at start, 1.0 at end

        # Base probs boosted by boundary proximity (e.g., 0.7 base + 0.3 bias max)
        down_prob = 0.3 + 0.4 * lower_bias
        up_prob_total = 0.3 + 0.4 * upper_bias

        orig_pos = position

        # Independent checks - can trigger both (rare) or either/neither
        if random.random() < down_prob:
            position = max(0, position - 1)
        if random.random() < up_prob_total:
            position = min(len(gradient) - 1, position + 1)

        # If no change, optionally stay or jitter back to original logic
        if position == orig_pos:
            # Optional: use original delta checks as fallback
            if seg_len * (position - 1) < distanceValue - delta < seg_len * position:
                position = max(0, position - 1)
            elif seg_len * position < distanceValue + delta < seg_len * (position + 1):
                position = min(len(gradient) - 1, position + 1)

        return gradient[position]

        return gradient[position]

    def generate_colorimage(self, gradient_colors=None, raster=None, dmc=False,mixing=0,DMC_colors=None,ui=None):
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
                gradient_colors = ct.COLORMAPS['viridis']

            peak = max(val for row in raster for val in row) or 1

            try:
                newGradiant,pairs = generateNewGradiant(gradient_colors, peak,mixing,DMC_colors,ui)
            except :
                newGradiant,pairs = generateGradiant(gradient_colors, peak,mixing,DMC_colors,ui)


            thread_count = ui.sb_thread_count.value()
            # print(newGradiant)
            newGradiantDisplay = [list(RGB)for RGB in newGradiant]
            # print(newGradiantDisplay)

            infoText = process_rgb_list(newGradiantDisplay, DMC_colors, ui)
            print(infoText)
            # ui.l_mixing_info.setText(infoText)

            air_color = lambda value: self.newInterpolate(newGradiant, value, peak)
            value_to_color = lambda value: wall_color if value == (-1) else unreachable_color if value == (
                -2) else air_color(value)
            # Convert to image
            image = self.raster_to_image(raster, value_to_color,newGradiant,peak)
            pprint(self.DMCCodeMaze)
            # image.filename = f"{self.name()}_colormap_{self._stamp()}.png"
            return image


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
        self.saveImagesFlag = False
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        with open("Dictionaries/DMC_Colors.json", "r") as f:
            self.DMC_colors = json.load(f)

        self.maze = None
        self.create_range()
        self.image = None
        self.original_pixmaps = {}
        self.sb_scale_prev_value = 1

        self.addColormapFromDMCCodes("testing4",[444,699,606,310])
        self.addColormapFromDMCCodes("testing2",[444,699])
        self.addColormapFromDMCCodes("Kiti Dragon",[817,347,349,350,351,3328,3712,352,760,761,353,3713])
        self.addColormapFromDMCCodes("Kiti slanesh",[550,35,718,600,602,603,605,153])
        self.addColormapFromDMCCodes("DMC red",[3705,3801,666,321,304,498,816,815,814])
        self.addColormapFromDMCCodes("DMC blue",[3841,3325,3755,334,322,312,803,336,823,939])
        self.addColormapFromDMCCodes("DMC magma",[310,3371,939,550,552,718,3803,309,350,721,947,3827,3855,727])
        self.addColormapFromDMCCodes("DMC redyellowblue",[939,796,803,3760,597,598,504,3823,3856,402,351,3830,3831,3685,938])
        self.addColormapFromDMCCodes("DMC deepRed",[666,321,304,498,814,815,816])
        self.addColormapFromDMCCodes("DMC newRed",[321,817,304,498,814,815,816,3350,3731])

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
        self.ui.pb_save_maze.clicked.connect(self.store)
        self.ui.pb_load_maze.clicked.connect(self.load)
        self.ui.pb_print_solution.clicked.connect(self.printSolution)
        self.ui.pb_save_images.clicked.connect(self.setSaveImagesFlag)


        self.ui.sb_scale.valueChanged.connect(self.on_value_changed)

        self.ui.pb_solution.clicked.connect(lambda :self.ui.sw_images.setCurrentIndex(4))
        self.ui.pb_algo.clicked.connect(lambda :self.ui.sw_images.setCurrentIndex(2))
        self.ui.pb_basic.clicked.connect(lambda :self.ui.sw_images.setCurrentIndex(3))
        self.ui.pb_heatmap.clicked.connect(lambda :self.ui.sw_images.setCurrentIndex(1))
        self.ui.pb_heatmap_reverse.clicked.connect(lambda :self.ui.sw_images.setCurrentIndex(0))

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
        print(rgbRange)
    # Open Animation Helper menu
    # def anim(self):
    #     new_maze = animation_helper()
    #     if new_maze is not None:
    #         maze = new_maze
    # Choose method + build new maze

    # Change color palette for image generation
    def color(self):
        self.maze.colormap_name = self.ui.cb_colors.currentText()

    # Set new maze building size
    # Set new maze entrance & exit
    def goal(self):
        self.maze.set_entrance(self.ui.sb_in_coord_x.value(), self.ui.sb_in_coord_y.value())
        self.maze.set_exit(self.ui.sb_out_coord_x.value(), self.ui.sb_out_coord_y.value())


    def on_value_changed(self, new_value):
        labels = [label for label in self.findChildren(QLabel)
                  if label.objectName() and label.objectName().startswith("il")]

        for label in labels:
            if label.objectName() not in self.original_pixmaps:
                continue  # Skip if no original stored

            original = self.original_pixmaps[label.objectName()]
            scale_factor = new_value  # 1=1x, 2=2x, 3=3x, etc.

            # Always scale FROM ORIGINAL by current scale_factor
            scaled = original.scaled(
                original.width() * scale_factor,
                original.height() * scale_factor,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation
            )
            label.setPixmap(scaled)

        self.sb_scale_prev_value = new_value

    def storeOriginalPixmap(self, label):
        """Call this when images are first loaded"""
        if label.pixmap() and label.objectName():
            self.original_pixmaps[label.objectName()] = label.pixmap().copy()

    def img(self):  # Generate image of maze

        image = self.maze.generate_image(
            raster=self.maze.generate_raster(
                wall_air_ratio=self.maze.basic_ratio
            )
        )
        pixmap, toSave = getPixmap(image)
        pixmap = pixmap.scaled(pixmap.width()*self.ui.sb_scale.value(),
                      pixmap.height()*self.ui.sb_scale.value(),
                      Qt.AspectRatioMode.KeepAspectRatio,
                      Qt.TransformationMode.FastTransformation)
        self.ui.il_maze.setPixmap(pixmap)
        self.storeOriginalPixmap(self.ui.il_maze)

        return toSave,f"{self.maze.filenameStandard}maze"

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
        pixmap = pixmap.scaled(pixmap.width() * self.ui.sb_scale.value(),
                               pixmap.height() * self.ui.sb_scale.value(),
                               Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.FastTransformation)
        self.ui.il_algo.setPixmap(pixmap)
        self.storeOriginalPixmap(self.ui.il_algo)
        return toSave,f"{self.maze.filenameStandard}maze_algo"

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
        print(invert,"_"*100)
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
        pixmap = pixmap.scaled(pixmap.width() * self.ui.sb_scale.value(),
                               pixmap.height() * self.ui.sb_scale.value(),
                               Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.FastTransformation)

        if invert:
            print(invert)
            self.ui.il_heatmap_reversed.setPixmap(pixmap)
            self.storeOriginalPixmap(self.ui.il_heatmap_reversed)
            if self.isDMC:
                return toSave,f"{self.maze.filenameHeatMap}maze_heatMap/Reversed/Mixing{self.ui.sb_mixing_mult.value()}"
            else:
                return toSave,f"{self.maze.filenameHeatMap}maze_heatMap/Reversed"
        else:
            self.ui.il_heatmap.setPixmap(pixmap)
            self.storeOriginalPixmap(self.ui.il_heatmap)
            if self.isDMC:
                return toSave,f"{self.maze.filenameHeatMap}maze_heatMap/classic/Mixing{self.ui.sb_mixing_mult.value()}"
            else:
                return toSave,f"{self.maze.filenameHeatMap}maze_heatMap/classic"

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
        pixmap = pixmap.scaled(pixmap.width() * self.ui.sb_scale.value(),
                               pixmap.height() * self.ui.sb_scale.value(),
                               Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.FastTransformation)

        self.ui.il_solution.setPixmap(pixmap)
        self.storeOriginalPixmap(self.ui.il_solution)
        return toSave,f"{self.maze.filenameStandard}maze_solution"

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
    def saveImages(self, images):
        images.append((self.maze.makeGrid(self.maze.DMCCodeMaze),f"{self.maze.filenameHeatMap}maze_heatMap/Grid/Mixing{self.ui.sb_mixing_mult.value()}"))
        for image,name in images:
            folder = self.maze.filenameBase
            if name.split("/") != 1:
                # print(f"{folder}{'/'.join(name.split("/")[:-1])}")
                os.makedirs(f"{folder}{'/'.join(name.split("/")[:-1])}",exist_ok=True)
            if image is not None:
                image.save(f"{folder}{name}.png")


    # Store maze to temporary storage file
    def store(self):
        with open(f"{self.maze.filenameRoot}save{self.maze.mazeName}.txt", 'w') as file:
            data = f"{self.maze.mazeName},{self.maze.width},{self.maze.height}"
            file.write(data)
        # with open(MAZE_STORAGE_FILE,'wb') as file:
        # pickle.dump(maze, file, pickle.HIGHEST_PROTOCOL)

    def load(self):
        fname, _ = QFileDialog.getOpenFileName(
            None,
            "Select a file",
            f"Mazes",
            "Text Files (*.txt)"
        )
        print(fname,"*"*100)
        if fname != "":
            with open(f"{fname}", 'r') as file:
                data = file.read()
                info = data.split(",")
                print(info[1], info[2],info[0])
                self.ui.sb_size_x.setValue(int(info[1]))
                self.ui.sb_size_y.setValue(int(info[2]))
                self.maze = namedMaze(int(info[1]), int(info[2]),info[0])
                self.maze.clear()
                test("after make maze load")
                self.generateImages()

    def closeEvent(self, event: QCloseEvent):
        # self.saveSetting()
        # print("close")
        super().closeEvent(event)

    def rebuild(self):
        self.build()
    def build(self):
        self.entrance_exit_max_coord()
        # print(self.sender())
        if self.sender() == self.ui.pb_generate_maze or self.sender() is None:
            if self.maze is not None:
                self.maze.newMazeName()
        self.maze = namedMaze(self.ui.sb_size_x.value(), self.ui.sb_size_y.value(),self.maze.mazeName if self.maze is not None else None)
        self.maze.buildMaze(self.ui.cb_algo.currentText())
        self.generateImages()

    def generateImages(self):
        self.ratio()

        self.goal()

        self.color()
        # self.maze.compute_solution()
        if self.ui.cb_auto_save_images.isChecked() or self.saveImagesFlag:
            self.maze.constructFilename(self.isDMC,self.fromSolution,self.maze)
        imgSol = self.imgsol()
        img = self.img()
        imgAlg = self.imgalg()
        self.maze.compute_distances(fromSolution=self.ui.cb_from_solution.isChecked())
        imgDistance = self.imgdst(False)
        imgDistanceInverted = self.imgdst(True)
        images = [img,imgSol,imgAlg,imgDistance,imgDistanceInverted]

        if self.ui.cb_auto_save_images.isChecked():
            self.saveImages(images)
        if self.saveImagesFlag:
            self.saveImages(images)
            self.saveImagesFlag = False
        self.setWindowTitle(f"{self.maze.mazeName}-{self.maze.currentAlgo}-{self.maze.colormap_name}{'-DMC' if self.isDMC else ''}{'-From Solution' if self.fromSolution else ''}")

    def DMCToggle(self):
        self.isDMC = self.ui.cb_is_DMC.isChecked()
        self.generateImages()

    def fromSolutionToggle(self):
        self.fromSolution = self.ui.cb_from_solution.isChecked()
        self.generateImages()

    def printSolution(self):
        print(type(self.maze.solution))

    def setSaveImagesFlag(self):
        self.saveImagesFlag = True
        self.generateImages()
