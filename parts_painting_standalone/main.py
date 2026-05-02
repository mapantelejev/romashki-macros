"""
Главный файл приложения Parts Painting.
Запускает GUI для управления покраской компонентов в Компас-3D.
"""

import sys
import os

# Устанавливаем директорию ресурсов
import resources_lite
resources_lite.set_bundle_dir_by_main_file(__file__)

from PyQt5 import QtCore, QtGui, QtWidgets

import core_lite
import config_lite
import widgets_lite
from widgets_lite import PaintInputWidget, StringListSelector, ButtonWithList


class PartsPaintingWindow(QtWidgets.QMainWindow):
    """Главное окно приложения."""
    
    DATA_ROLE_PAINT_DATA = 100
    
    def __init__(self):
        super().__init__()
        
        # Инициализация конфигурации
        config_lite.config.init()
        
        self.setWindowTitle("Parts Painting - Покраска компонентов")
        self.setMinimumSize(500, 600)
        
        # Создаём центральный виджет
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QtWidgets.QVBoxLayout()
        layout.setAlignment(QtCore.Qt.AlignTop)
        central_widget.setLayout(layout)
        
        # Чекбокс рекурсивной покраски
        self.cb_recursive = QtWidgets.QCheckBox("Рекурсивно красить все дочерние компоненты")
        self.cb_recursive.setToolTip(
            "Включить или отключить опцию рекурсивной покраски\n"
            "не только выбранных компонентов, но и входящих\n"
            "в него компонентов по всем уровням.\n\n"
            "Компоновочная геометрия и исключенные из расчета\n"
            "компоненты и их дочерние компоненты не красятся."
        )
        self.cb_recursive.setChecked(config_lite.config.get("do_paint_children", False))
        self.cb_recursive.stateChanged.connect(self._on_recursive_changed)
        layout.addWidget(self.cb_recursive)
        
        # Кнопка сохранения текущей краски
        self.btn_save_current = QtWidgets.QPushButton("Сохранить краску текущей модели")
        self.btn_save_current.setIcon(self._get_icon("paint_pipette"))
        self.btn_save_current.clicked.connect(self._save_current_paint)
        layout.addWidget(self.btn_save_current)
        
        # Селектор красок
        def create_item(name="#909090", paint=core_lite.DEFAULT_PAINT):
            item = QtGui.QStandardItem()
            item.setData(name, QtCore.Qt.DisplayRole)
            item.setData(paint, self.DATA_ROLE_PAINT_DATA)
            item.setIcon(widgets_lite.get_icon_from_color(paint[0]))
            return item
        
        self.paints_selector = StringListSelector(create_item)
        self.paints_selector.add_custom_button(self.btn_save_current)
        
        # Загружаем сохранённые краски
        for name, paint_data in config_lite.config.get("paints_list", []):
            item = QtGui.QStandardItem()
            item.setData(name, QtCore.Qt.DisplayRole)
            item.setData(paint_data, self.DATA_ROLE_PAINT_DATA)
            item.setIcon(widgets_lite.get_icon_from_color(paint_data[0]))
            self.paints_selector.add_new_item(item)
        
        # Если список пуст, добавляем краску по умолчанию
        if config_lite.config.get("paints_list", []) == []:
            item = create_item("Стандартная краска", core_lite.DEFAULT_PAINT)
            self.paints_selector.add_new_item(item)
        
        layout.addWidget(self.paints_selector)
        
        # Виджет ввода параметров краски
        self.paint_input = PaintInputWidget()
        self.paint_input.setEnabled(False)
        layout.addWidget(self.paint_input)
        
        # Подключаем сигналы
        self.paint_input.data_edited.connect(self._on_paint_data_changed)
        self.paints_selector.selection_changed.connect(self._on_selection_changed)
        self.paints_selector.list_changed.connect(self._on_list_changed)
        
        # Панель инструментов с кнопкой покраски
        toolbar = self.addToolBar("Покраска")
        
        self.btn_paint = ButtonWithList(
            self._get_icon("paint_bucket"),
            "Покрасить"
        )
        self.btn_paint.clicked.connect(lambda: self._apply_paint(0))
        self.btn_paint.setToolTip("Покрасить текущую модель первой краской в списке")
        
        # Заполняем меню красками
        self._update_paint_menu()
        
        # Действие "По исходному объекту"
        self.btn_paint.menu().addSeparator()
        action_owner = QtWidgets.QAction(
            self._get_icon("paint"),
            "Покрасить 'По исходному объекту'"
        )
        action_owner.setToolTip("Покрасить выбранные компоненты способом 'По исходному объекту'")
        action_owner.triggered.connect(self._paint_like_owner)
        self.btn_paint.menu().addAction(action_owner)
        
        # Опция рекурсии в меню
        self.btn_paint.menu().addSeparator()
        self.action_recursive = QtWidgets.QAction("Красить все дочерние компоненты", self)
        self.action_recursive.setCheckable(True)
        self.action_recursive.setChecked(config_lite.config.get("do_paint_children", False))
        self.action_recursive.toggled.connect(self._on_recursive_changed)
        self.btn_paint.menu().addAction(self.action_recursive)
        
        # Настройки
        self.btn_paint.menu().addSeparator()
        self.btn_paint.menu().addAction(
            self._get_icon("settings"),
            "Настроить список...",
            self.show_settings
        )
        
        toolbar.addWidget(self.btn_paint)
        
        # Статус бар
        self.statusBar().showMessage("Готов к работе. Убедитесь, что Компас-3D запущен.")
        
        # Снимаем выделение
        self.paints_selector.clear_selection()
    
    def _get_icon(self, name: str) -> QtGui.QIcon:
        """Получает иконку по имени (заглушка)."""
        # В реальной версии здесь была бы загрузка SVG
        # Для простоты используем стандартные иконки
        if name == "paint_bucket":
            return QtGui.QIcon.fromTheme("color-picker", QtGui.QIcon())
        elif name == "paint_pipette":
            return QtGui.QIcon.fromTheme("color-picker", QtGui.QIcon())
        elif name == "paint":
            return QtGui.QIcon.fromTheme("color-picker", QtGui.QIcon())
        elif name == "settings":
            return QtGui.QIcon.fromTheme("preferences-system", QtGui.QIcon())
        return QtGui.QIcon()
    
    def _on_recursive_changed(self, state):
        """Обработка изменения опции рекурсии."""
        is_checked = self.cb_recursive.isChecked()
        config_lite.config.set("do_paint_children", is_checked)
        self.action_recursive.setChecked(is_checked)
        config_lite.config.save()
    
    def _on_selection_changed(self):
        """Обработка изменения выделения в списке красок."""
        item = self.paints_selector.get_one_selected_item()
        if item is not None:
            self.paint_input.setEnabled(True)
            paint_data = item.data(self.DATA_ROLE_PAINT_DATA)
            self.paint_input.set_data(paint_data)
        else:
            self.paint_input.setEnabled(False)
            self.paint_input.clear()
    
    def _on_paint_data_changed(self):
        """Обработка изменения параметров краски."""
        paint_data = self.paint_input.get_data()
        item = self.paints_selector.get_one_selected_item()
        
        if item is not None:
            name = item.data(QtCore.Qt.DisplayRole)
            # Обновляем имя если это HEX-цвет
            if name.startswith("#"):
                new_name = widgets_lite.pretty_print_color(paint_data[0])
                item.setData(new_name, QtCore.Qt.DisplayRole)
            
            item.setData(paint_data, self.DATA_ROLE_PAINT_DATA)
            item.setIcon(widgets_lite.get_icon_from_color(paint_data[0]))
            
            self._save_paints_list()
    
    def _on_list_changed(self):
        """Обработка изменения списка красок."""
        self._update_paint_menu()
        self._save_paints_list()
    
    def _save_paints_list(self):
        """Сохраняет список красок в конфиг."""
        paints_list = []
        for item in self.paints_selector.iterate_items():
            name = item.data(QtCore.Qt.DisplayRole)
            paint_data = item.data(self.DATA_ROLE_PAINT_DATA)
            paints_list.append([name, paint_data])
        
        config_lite.config.set("paints_list", paints_list)
        config_lite.config.save()
    
    def _update_paint_menu(self):
        """Обновляет меню кнопки покраски."""
        # Очищаем старые действия (кроме разделителей и постоянных)
        menu = self.btn_paint.menu()
        actions = menu.actions()
        for action in actions:
            if action.isSeparator() or \
               "По исходному объекту" in action.text() or \
               "дочерние компоненты" in action.text() or \
               "Настроить" in action.text():
                continue
            menu.removeAction(action)
        
        # Добавляем действия для каждой краски
        paints_list = config_lite.config.get("paints_list", [])
        for i, (name, paint) in enumerate(paints_list):
            icon = widgets_lite.get_icon_from_color(paint[0])
            action = QtWidgets.QAction(icon, name, self)
            action.triggered.connect(lambda checked, idx=i: self._apply_paint(idx))
            menu.insertAction(menu.actions()[0], action)  # Вставляем перед первым элементом
    
    def _save_current_paint(self):
        """Сохраняет текущую краску модели."""
        try:
            QtWidgets.qApp.setOverrideCursor(QtCore.Qt.WaitCursor)
            
            paint_data = core_lite.get_current_color()
            name = widgets_lite.pretty_print_color(paint_data[0])
            
            def create_item(n=name, p=paint_data):
                item = QtGui.QStandardItem()
                item.setData(n, QtCore.Qt.DisplayRole)
                item.setData(p, self.DATA_ROLE_PAINT_DATA)
                item.setIcon(widgets_lite.get_icon_from_color(p[0]))
                return item
            
            item = create_item()
            self.paints_selector.add_new_item(item)
            self._save_paints_list()
            
            self.statusBar().showMessage("Краска сохранена", 2000)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить краску:\n{e}")
        finally:
            QtWidgets.qApp.restoreOverrideCursor()
    
    def _apply_paint(self, paint_index: int):
        """Применяет краску с указанным индексом."""
        try:
            QtWidgets.qApp.setOverrideCursor(QtCore.Qt.WaitCursor)
            
            paints_list = config_lite.config.get("paints_list", [])
            if paint_index < len(paints_list):
                name, paint = paints_list[paint_index]
            else:
                paint = core_lite.DEFAULT_PAINT
            
            is_recursive = config_lite.config.get("do_paint_children", False)
            core_lite.paint_parts(paint, core_lite.UseColorEnum.useColorOur, is_recursive)
            
            self.statusBar().showMessage("Покраска выполнена", 2000)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось выполнить покраску:\n{e}")
        finally:
            QtWidgets.qApp.restoreOverrideCursor()
    
    def _paint_like_owner(self):
        """Красит 'По исходному объекту'."""
        try:
            QtWidgets.qApp.setOverrideCursor(QtCore.Qt.WaitCursor)
            
            is_recursive = config_lite.config.get("do_paint_children", False)
            core_lite.paint_parts(None, core_lite.UseColorEnum.useColorOwner, is_recursive)
            
            self.statusBar().showMessage("Покраска выполнена", 2000)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Ошибка", f"Не удалось выполнить покраску:\n{e}")
        finally:
            QtWidgets.qApp.restoreOverrideCursor()
    
    def show_settings(self):
        """Показывает окно настроек (простая версия)."""
        QtWidgets.QMessageBox.information(
            self,
            "Настройки",
            "Настройки красок доступны в главном окне.\n\n"
            f"Файл конфигурации:\n{config_lite.get_config_filepath()}"
        )


def main():
    """Точка входа приложения."""
    # Проверяем запущен ли Компас
    if not core_lite.is_kompas_running():
        reply = QtWidgets.QMessageBox.warning(
            None,
            "Компас-3D не запущен",
            "Компас-3D не обнаружен. Запустите Компас-3D и попробуйте снова.\n\n"
            "Продолжить?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No
        )
        if reply == QtWidgets.QMessageBox.No:
            sys.exit(1)
    
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("Parts Painting")
    app.setOrganizationName("Romashki Macros")
    
    window = PartsPaintingWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
