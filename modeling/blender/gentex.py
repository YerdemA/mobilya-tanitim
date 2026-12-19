import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import textures
print(textures.gen_all(os.path.join(os.path.dirname(__file__), '..', 'textures')))
