"""Where things lie. WORK is this project's own; the other two are not part of the repository: MAP is the 3D map of the building that the models are
built from (its folder app, beside this project), PICTURES the folder of the official pictures. Elsewhere on another computer: set PV_MAP, PV_PICTURES."""
import os
ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../..').replace('\\', '/') + '/'; WORK = ROOT + 'studio/work/'
def _at(name, usual): return os.path.abspath(os.environ.get(name) or ROOT + usual).replace('\\', '/') + '/'
MAP = _at('PV_MAP', '../parkvillas-3d-v0.4-project/app'); PICTURES = _at('PV_PICTURES', '../../Parkvillas Amenities')
