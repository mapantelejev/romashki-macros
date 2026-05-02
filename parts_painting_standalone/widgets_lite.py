"""
Упрощённые GUI виджеты для макроса parts_painting.
"""

from PyQt5 import QtCore, QtGui, QtWidgets
import re


# ============================================================================
# Вспомогательные функции
# ============================================================================

def get_icon_from_color(color: int, size: int = 16) -> QtGui.QIcon:
    """Создаёт иконку из цвета."""
    r = (color & 0xff0000) >> 16
    g = (color & 0x00ff00) >> 8
    b = color & 0x0000ff
    
    pixmap = QtGui.QPixmap(size, size)
    pixmap.fill(QtGui.QColor(r, g, b))
    
    # Добавляем рамку
    painter = QtGui.QPainter(pixmap)
    painter.setPen(QtGui.QPen(QtCore.Qt.black, 1))
    painter.drawRect(0, 0, size - 1, size - 1)
    painter.end()
    
    return QtGui.QIcon(pixmap)


def get_monospace_font() -> QtGui.QFont:
    """Возвращает моноширинный шрифт."""
    font = QtGui.QFont("Consolas", 9)
    if not font.exactMatch():
        font = QtGui.QFont("Courier New", 9)
    return font


def pretty_print_color(color: int) -> str:
    """Возвращает строковое представление цвета в HTML-нотации: #RRGGBB."""
    return "#" + hex(color)[2:].rjust(6, "0")


# ============================================================================
# Виджет выбора цвета
# ============================================================================

class WidgetColorSelect(QtWidgets.QWidget):
    """Виджет для выбора цвета с кнопкой и отображением."""
    
    color_changed = QtCore.pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self._color = 0x909090  # Серый по умолчанию
        
        layout = QtWidgets.QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        
        # Кнопка с цветом
        self._btn_color = QtWidgets.QPushButton()
        self._btn_color.setFixedSize(40, 25)
        self._btn_color.clicked.connect(self._choose_color)
        layout.addWidget(self._btn_color)
        
        # Поле ввода HEX
        self._edit_hex = QtWidgets.QLineEdit()
        self._edit_hex.setFixedWidth(80)
        self._edit_hex.setFont(get_monospace_font())
        self._edit_hex.textChanged.connect(self._hex_changed)
        layout.addWidget(self._edit_hex)
        
        self._update_display()
    
    def _update_display(self):
        """Обновляет отображение цвета."""
        r = (self._color & 0xff0000) >> 16
        g = (self._color & 0x00ff00) >> 8
        b = self._color & 0x0000ff
        
        self._btn_color.setStyleSheet(
            f"background-color: rgb({r}, {g}, {b}); border: 1px solid black;"
        )
        
        hex_str = pretty_print_color(self._color)
        if self._edit_hex.text().upper() != hex_str.upper():
            self._edit_hex.setText(hex_str)
    
    def _choose_color(self):
        """Открывает диалог выбора цвета."""
        current = QtGui.QColor(
            (self._color & 0xff0000) >> 16,
            (self._color & 0x00ff00) >> 8,
            self._color & 0x0000ff
        )
        
        color = QtWidgets.QColorDialog.getColor(current, self, "Выберите цвет")
        
        if color.isValid():
            self._color = (color.red() << 16) | (color.green() << 8) | color.blue()
            self._update_display()
            self.color_changed.emit()
    
    def _hex_changed(self, text: str):
        """Обрабатывает изменение HEX-значения."""
        match = re.match(r'^#?([0-9a-fA-F]{6})$', text)
        if match:
            hex_val = match.group(1)
            self._color = int(hex_val, 16)
            self._update_display()
            self.color_changed.emit()
    
    def get_color(self) -> int:
        """Возвращает текущий цвет в формате 0xRRGGBB."""
        return self._color
    
    def set_color(self, color: int):
        """Устанавливает цвет в формате 0xRRGGBB."""
        self._color = color
        self._update_display()


# ============================================================================
# Слайдер с подписью
# ============================================================================

class SliderWithLabel(QtWidgets.QWidget):
    """Слайдер с меткой значения."""
    
    value_changed = QtCore.pyqtSignal(int)
    
    def __init__(self, label: str, min_val: int = 0, max_val: int = 100, parent=None):
        super().__init__(parent)
        
        layout = QtWidgets.QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        
        # Метка
        self._lbl_label = QtWidgets.QLabel(label)
        self._lbl_label.setFixedWidth(100)
        layout.addWidget(self._lbl_label)
        
        # Слайдер
        self._slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self._slider.setRange(min_val, max_val)
        self._slider.setPageStep(10)
        self._slider.setSingleStep(1)
        self._slider.setTickInterval(10)
        self._slider.setTickPosition(QtWidgets.QSlider.TicksBelow)
        self._slider.valueChanged.connect(self._on_value_changed)
        layout.addWidget(self._slider)
        
        # Значение
        self._lbl_value = QtWidgets.QLabel("  0")
        self._lbl_value.setFont(get_monospace_font())
        self._lbl_value.setFixedWidth(40)
        layout.addWidget(self._lbl_value)
    
    def _on_value_changed(self, value: int):
        self._lbl_value.setText(str(value).rjust(3))
        self.value_changed.emit(value)
    
    def value(self) -> int:
        return self._slider.value()
    
    def setValue(self, value: int):
        self._slider.setValue(value)


# ============================================================================
# Виджет ввода параметров краски
# ============================================================================

class PaintInputWidget(QtWidgets.QWidget):
    """Виджет для ввода всех параметров краски."""
    
    data_edited = QtCore.pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self._csw = WidgetColorSelect()
        self._csw.color_changed.connect(lambda: self.data_edited.emit())
        
        layout = QtWidgets.QGridLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        
        # Цвет
        layout.addWidget(QtWidgets.QLabel("Цвет:"), 0, 0, 1, 1)
        layout.addWidget(self._csw, 0, 1, 1, 2)
        
        # Слайдеры
        self._slider_ambient = SliderWithLabel("Общий цвет:", 0, 100)
        self._slider_diffuse = SliderWithLabel("Диффузия:", 0, 100)
        self._slider_specularity = SliderWithLabel("Зеркальность:", 0, 100)
        self._slider_shininess = SliderWithLabel("Блеск:", 0, 100)
        self._slider_transparency = SliderWithLabel("Прозрачность:", 0, 100)
        self._slider_emission = SliderWithLabel("Излучение:", 0, 100)
        
        for i, slider in enumerate([
            self._slider_ambient,
            self._slider_diffuse,
            self._slider_specularity,
            self._slider_shininess,
            self._slider_transparency,
            self._slider_emission,
        ]):
            slider.value_changed.connect(lambda: self.data_edited.emit())
            layout.addWidget(slider, i + 1, 0, 1, 3)
        
        self.clear()
    
    def clear(self):
        """Сбрасывает к значениям по умолчанию."""
        from core_lite import DEFAULT_PAINT
        self.set_data(DEFAULT_PAINT)
    
    def get_data(self):
        """Возвращает параметры краски."""
        color = self._csw.get_color()
        Am = self._slider_ambient.value() / 100
        Di = self._slider_diffuse.value() / 100
        Sp = self._slider_specularity.value() / 100
        Sh = self._slider_shininess.value() / 100
        Tr = self._slider_transparency.value() / 100
        Em = self._slider_emission.value() / 100
        return (color, Am, Di, Sp, Sh, Tr, Em)
    
    def set_data(self, paint_data):
        """Устанавливает параметры краски."""
        color, Am, Di, Sp, Sh, Tr, Em = paint_data
        self._csw.set_color(color)
        self._slider_ambient.setValue(round(Am * 100))
        self._slider_diffuse.setValue(round(Di * 100))
        self._slider_specularity.setValue(round(Sp * 100))
        self._slider_shininess.setValue(round(Sh * 100))
        self._slider_transparency.setValue(round(Tr * 100))
        self._slider_emission.setValue(round(Em * 100))


# ============================================================================
# Селектор списка красок
# ============================================================================

class StringListSelector(QtWidgets.QWidget):
    """Виджет для выбора элемента из списка с кнопками управления."""
    
    selection_changed = QtCore.pyqtSignal()
    list_changed = QtCore.pyqtSignal()
    
    def __init__(self, create_item_func, parent=None):
        """
        Args:
            create_item_func: Функция для создания нового элемента списка
        """
        super().__init__(parent)
        self._create_item_func = create_item_func
        
        layout = QtWidgets.QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        
        # Список
        self._list_view = QtWidgets.QListView()
        self._model = QtGui.QStandardItemModel()
        self._list_view.setModel(self._model)
        self._list_view.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self._list_view.selectionModel().selectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self._list_view)
        
        # Кнопки
        btn_layout = QtWidgets.QHBoxLayout()
        
        self._btn_add = QtWidgets.QPushButton("Добавить")
        self._btn_add.clicked.connect(self._add_item)
        btn_layout.addWidget(self._btn_add)
        
        self._btn_remove = QtWidgets.QPushButton("Удалить")
        self._btn_remove.clicked.connect(self._remove_item)
        btn_layout.addWidget(self._btn_remove)
        
        self._custom_button = None
        
        layout.addLayout(btn_layout)
    
    def add_custom_button(self, button: QtWidgets.QPushButton):
        """Добавляет пользовательскую кнопку."""
        if self._custom_button:
            self.layout().removeWidget(self._custom_button)
        self._custom_button = button
        self.layout().addWidget(button)
    
    def _add_item(self):
        """Добавляет новый элемент."""
        item = self._create_item_func()
        self._model.appendRow(item)
        self.list_changed.emit()
    
    def _remove_item(self):
        """Удаляет выбранный элемент."""
        indexes = self._list_view.selectedIndexes()
        if indexes:
            self._model.removeRow(indexes[0].row())
            self.list_changed.emit()
    
    def _on_selection_changed(self):
        """Обрабатывает изменение выделения."""
        self.selection_changed.emit()
    
    def add_new_item(self, item: QtGui.QStandardItem):
        """Добавляет готовый элемент."""
        self._model.appendRow(item)
    
    def iterate_items(self):
        """Итератор по всем элементам."""
        for i in range(self._model.rowCount()):
            yield self._model.item(i)
    
    def get_one_selected_item(self):
        """Возвращает выбранный элемент или None."""
        indexes = self._list_view.selectedIndexes()
        if indexes:
            return self._model.itemFromIndex(indexes[0])
        return None
    
    def clear_selection(self):
        """Снимает выделение."""
        self._list_view.clearSelection()


# ============================================================================
# Кнопка со списком
# ============================================================================

class ButtonWithList(QtWidgets.QToolButton):
    """Кнопка с выпадающим меню."""
    
    def __init__(self, icon, text, parent=None):
        super().__init__(parent)
        
        self.setIcon(icon)
        self.setText(text)
        self.setPopupMode(QtWidgets.QToolButton.MenuButtonPopup)
        self.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        
        self._menu = QtWidgets.QMenu(self)
        self.setMenu(self._menu)
    
    def menu(self):
        return self._menu
