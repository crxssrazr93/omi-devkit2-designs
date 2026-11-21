"""Circle with the Tron Legacy style faceplate.

Same case as ../circle, built from the same script with the faceplate set to "tron".
Output goes to this folder (export/ and omi_circle_tron.FCStd).

Run in FreeCAD: exec(open(".../circle_tron/build.py").read())
"""
import os

os.environ["OMI_CIRCLE_FACE"] = "tron"
_src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    if "__file__" in dir() else "/home/crxssrazr93/Desktop/Tools/omi-devkit2", "circle", "omi_circle.py")
try:
    exec(compile(open(_src).read(), _src, "exec"), {"__file__": _src, "__name__": "__main__"})
finally:
    os.environ["OMI_CIRCLE_FACE"] = "reactor"
