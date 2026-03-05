import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QLabel, QSlider, QVBoxLayout, QWidget
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QImage
from PIL import Image, ImageDraw, ImageFont


class ImageSliderWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Square Image with Size Slider")
        self.setGeometry(100, 100, 350, 250)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # Image display (actual size)
        self.image_label = QLabel()
        self.image_label.setMinimumSize(600, 600)  # Fit largest 50x50
        self.image_label.setStyleSheet("border: 2px solid black; background: white;")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.image_label)

        # Number slider (1-100)
        layout.addWidget(QLabel("Number (1-100):"))
        self.number_slider = QSlider(Qt.Orientation.Horizontal)
        self.number_slider.setMinimum(1)
        self.number_slider.setMaximum(100)
        self.number_slider.valueChanged.connect(self.update_image)
        layout.addWidget(self.number_slider)

        # Size slider (10-50) - square
        layout.addWidget(QLabel("Size (10-50 pixels):"))
        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setMinimum(100)
        self.size_slider.setMaximum(500)
        self.size_slider.valueChanged.connect(self.update_image)
        layout.addWidget(self.size_slider)

        # Current values
        self.value_label = QLabel("Number: 1 | Size: 10x10")
        layout.addWidget(self.value_label)

        self.update_image()

    def update_image(self, value=None):
        number = self.number_slider.value()
        size = self.size_slider.value()

        # Create square image (no scaling)
        img_pil = Image.new('RGB', (size, size), color='white')
        draw = ImageDraw.Draw(img_pil)

        # Adaptive font for square
        try:
            font_size =80
            font = ImageFont.truetype("Resources/Minecraftia.ttf", font_size)
        except:
            font = ImageFont.load_default()

        # Center text
        text = str(number)
        bbox = draw.textbbox((0, 0), text, font=font)
        print(bbox)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (size - text_width) // 2
        y = (size - text_height) // 2
        print(f"x: {x}, size {size} - width {text_width}")
        print(f"y: {y}, size {size} - height {text_height}")
        print()
        draw.text((x, y), text, font=font, fill='black')

        # Display actual size (no scaling)
        img_bytes = img_pil.tobytes('raw', 'RGB')
        qimg = QImage(img_bytes, size, size, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qimg)
        self.image_label.setPixmap(pixmap)
        self.image_label.setFixedSize(size + 4, size + 4)  # +4 for border

        self.value_label.setText(f"Number: {number} | Size: {size}x{size}")


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ImageSliderWindow()
    window.show()
    sys.exit(app.exec())
