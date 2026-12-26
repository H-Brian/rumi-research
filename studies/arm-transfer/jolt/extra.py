"""Generate a second native Jolt executable with shoulder command play.

From lab/jolt, see EXTRA.md. Keeps scara.cpp and CMakeLists.txt unchanged.
"""
from pathlib import Path
import hashlib

here = Path(__file__).resolve().parent
source = (here / 'scara.cpp').read_bytes()
if hashlib.sha256(source).hexdigest() != '6b976d9eb01c17b24b9e4755099e08c64b3ee92d2427216192a66104fce38252':
    raise RuntimeError('Expected the original frozen scara.cpp')
body = source.decode().replace(
    'int cadence=c.hz/20;',
    '''int cadence=c.hz/20;
 const double h=(c.name=="play25" ? .25 : c.name=="play50" ? .5 : 0.) * pi / 180.;
 double transmitted=init.shoulder;'''
).replace(
    'shoulder->SetTargetAngle(tar.shoulder-init.shoulder);',
    '''transmitted=std::max(tar.shoulder-h,std::min(tar.shoulder+h,transmitted));
   shoulder->SetTargetAngle(transmitted-init.shoulder);'''
)
(here / 'extra-scara.cpp').write_text(body)
(here / 'extra.cmake').write_text('''add_executable(play_scara extra-scara.cpp)
target_link_libraries(play_scara PRIVATE Jolt)
target_compile_options(play_scara PRIVATE -fno-rtti)
''')
