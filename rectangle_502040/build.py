"""Rectangle, alternative with the larger 502040 battery (about 400 to 500 mAh).

Same design as ../rectangle, built from the same script with the battery set to
502040: the case is 10 mm longer, the battery and the speaker chamber move down
with it. Output goes to this folder (export/ and omi_rect_502040.FCStd).

Run in FreeCAD: exec(open(".../rectangle_502040/build.py").read())
"""
import os

os.environ["OMI_RECT_BATTERY"] = "502040"
_src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    if "__file__" in dir() else "/home/crxssrazr93/Desktop/Tools/omi-devkit2", "rectangle", "omi_rect.py")
exec(compile(open(_src).read(), _src, "exec"), {"__file__": _src, "__name__": "__main__"})
