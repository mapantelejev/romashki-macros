"""
Упрощённое ядро для работы с Kompas API.
Содержит только функции, необходимые для макроса parts_painting.
"""

import Kompas6API5 as KAPI5
import KompasAPI7 as KAPI7
from win32com.client import Dispatch
import LDefin3D
import pythoncom

import typing
import os


# ============================================================================
# Типы данных
# ============================================================================

PaintData = tuple[int, float, float, float, float, float, float]
"""
1. `int` - цвет в формате `0xRRGGBB`;
2. `float` - Ambient (Общий цвет);
3. `float` - Diffuse (Диффузия);
4. `float` - Specularity (Зеркальность);
5. `float` - Shininess (Блеск);
6. `float` - Transparency (Прозрачность): 0 - непрозрачный, 1 - полностью прозрачный;
7. `float` - Emission (Излучение).
"""

DEFAULT_PAINT: PaintData = (0x909090, 0.5, 0.6, 0.8, 0.8, 0.0, 0.5)
""" Краска по умолчанию для деталей в Компас v16 """


class UseColorEnum:
    useColorUnknown = -1
    useColorOur = 0
    useColorOwner = 1
    useColorSource = 2
    useColorLayer = 3


# ============================================================================
# Работа с приложением Компас
# ============================================================================

def get_kompas_objects() -> tuple[KAPI5.KompasObject, KAPI7.IKompasAPIObject]:
    """Возвращает объекты Компас-API."""
    pythoncom.CoInitialize()
    
    iKompasObject5 = Dispatch('KOMPAS.Application.5')
    iKompasObject5 = KAPI5.KompasObject(
        iKompasObject5._oleobj_.QueryInterface(KAPI5.KompasObject.CLSID, pythoncom.IID_IDispatch)
    )
    
    iKompasObject7 = Dispatch('KOMPAS.Application.7')
    iKompasObject7 = KAPI7.IKompasAPIObject(
        iKompasObject7._oleobj_.QueryInterface(KAPI7.IKompasAPIObject.CLSID, pythoncom.IID_IDispatch)
    )
    
    return (iKompasObject5, iKompasObject7)


def get_app7() -> KAPI7.IApplication:
    """Возвращает объект приложения Компас-API v7."""
    app: KAPI7.IApplication = get_kompas_objects()[1].Application
    return app


def is_kompas_running() -> bool:
    """Проверяет, запущен ли Компас-3D."""
    try:
        pythoncom.connect('KOMPAS.Application.5')
        app = get_app7()
        if not app.Visible:
            app.Visible = True
        return True
    except Exception:
        return False


# ============================================================================
# Преобразование цвета
# ============================================================================

def color_traditional_to_kompas(color_traditional: int) -> int:
    """Преобразование цвета из 0xRRGGBB в формат Компаса 0xBBGGRR."""
    r = (color_traditional & 0xff0000) >> 16
    g = (color_traditional & 0x00ff00) >> 8
    b = color_traditional & 0x0000ff
    return (b << 16) | (g << 8) | r


def color_kompas_to_traditional(color_kompas: int) -> int:
    """Преобразование цвета из 0xBBGGRR в традиционный 0xRRGGBB."""
    r = color_kompas & 0x0000ff
    g = (color_kompas & 0x00ff00) >> 8
    b = (color_kompas & 0xff0000) >> 16
    return (r << 16) | (g << 8) | b


def pretty_print_color(color: int) -> str:
    """Возвращает строковое представление цвета в HTML-нотации: #RRGGBB."""
    return "#" + hex(color)[2:].rjust(6, "0")


# ============================================================================
# Работа с документами и компонентами
# ============================================================================

def open_part(filepath: str = "", is_hidden: bool = False) -> tuple:
    """
    Открывает документ 3D-модели и возвращает объекты документа и его компонента верхнего уровня.
    Если filepath == "", используется активный документ.
    """
    if filepath == "":
        app = get_app7()
        active_doc = app.ActiveDocument
        return (active_doc, active_doc.TopPart)
    
    from win32com.client import Dispatch
    app = get_app7()
    docs = app.Documents
    
    filepath = os.path.abspath(filepath)
    if not os.path.isfile(filepath):
        raise Exception(f"Файл не существует или не является файлом: '{filepath}'")
    
    for i in range(docs.Count):
        doc = docs.Item(i)
        if doc.PathName == filepath:
            print("Найден среди открытых:", repr(filepath))
            break
    else:
        doc = docs.Open(filepath, not is_hidden, False)
    
    if doc is None:
        raise Exception(f"Не удается открыть документ '{filepath}'")
    
    return (doc, doc.TopPart)


# ============================================================================
# Работа с выделением
# ============================================================================

def get_selected(active_doc, classes: tuple = (object,)) -> list:
    """
    Возвращает список выбранных объектов с фильтрацией по типам classes.
    """
    sm: KAPI7.ISelectionManager = active_doc.SelectionManager
    
    if sm.SelectedObjects is None:
        s_objs = []
    elif isinstance(sm.SelectedObjects, tuple):
        s_objs = sm.SelectedObjects
    else:
        s_objs = [sm.SelectedObjects]
    
    print(f"Выбрано {len(s_objs)} объектов:", s_objs)
    
    objects = []
    for obj in s_objs:
        if obj is not None and isinstance(obj, classes):
            objects.append(obj)
    
    return objects


# ============================================================================
# Итерация по дочерним компонентам
# ============================================================================

def apply_to_children_r(part, function: typing.Callable) -> None:
    """
    Рекурсивно применяет функцию function к компонентам модели part.
    
    function(child_part) -> bool:
        Если возвращает False, дочерние компоненты child_part не итерируются.
    """
    parts = part.Parts
    for i in range(parts.Count):
        p = parts.Part(i)
        if function(p):
            apply_to_children_r(p, function)


# ============================================================================
# Основные функции макроса
# ============================================================================

def paint_parts(
    paint: PaintData | None,
    useColor=UseColorEnum.useColorOur,
    is_recursive=False,
) -> None:
    """
    Покраска компонентов.
    
    Args:
        paint: Параметры краски или None для использования цвета хозяина
        useColor: Режим покраски (useColorOur, useColorOwner, etc.)
        is_recursive: Рекурсивная покраска дочерних компонентов
    """
    def apply_color(part) -> bool:
        # Пропускаем компоновочную геометрию и исключённые компоненты
        if hasattr(part, 'IsLayoutGeometry') and part.IsLayoutGeometry:
            print(f"Пропускается (компоновка): {part.Marking} {part.Name}")
            return False
        
        if hasattr(part, 'Excluded') and part.Excluded:
            print(f"Пропускается (исключён): {part.Marking} {part.Name}")
            return False
        
        print(f"Перекрашивается: {part.Marking} {part.Name}")
        
        cp = KAPI7.IColorParam7(part)
        cp.UseColor = useColor
        
        if useColor == UseColorEnum.useColorOur:
            assert paint is not None
            color, Am, Di, Sp, Sh, Tr, Em = paint
            color_kompas = color_traditional_to_kompas(color)
            cp.SetAdvancedColor(color_kompas, Am, Di, Sp, Sh, 1 - Tr, Em)
        
        part.Update()
        return True
    
    doc, toppart = open_part()
    parts = get_selected(doc, type(toppart))
    
    if len(parts) == 0:
        if is_recursive:
            raise Exception(
                "Не допускается рекурсивное перекрашивание текущей модели и всех её дочерних компонентов. "
                "Выберите каждый нужный компонент отдельно."
            )
        print("Компоненты не выбраны. Будет перекрашиваться текущая модель.")
        parts.append(toppart)
    else:
        print(f"Выбрано компонентов: {len(parts)}.")
    
    for part in parts:
        apply_color(part)
    
    if is_recursive:
        for part in parts:
            apply_to_children_r(part, apply_color)
    
    print("Перекрашивание окончено.")


def get_current_color() -> PaintData:
    """Получает текущие параметры цвета активной модели."""
    doc, part = open_part()
    cp = KAPI7.IColorParam7(part)
    _, color_kompas, Am, Di, Sp, Sh, Tr, Em = cp.GetAdvancedColor()
    Tr = 1 - Tr
    color = color_kompas_to_traditional(color_kompas)
    paint = [color, Am, Di, Sp, Sh, Tr, Em]
    print("Текущие параметры:", paint)
    return paint


if __name__ == "__main__":
    # Тестовый запуск
    if is_kompas_running():
        print("Компас запущен")
        paint_parts(DEFAULT_PAINT, UseColorEnum.useColorOur, False)
    else:
        print("Компас не запущен")
