import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drawlib import *
import time; t=time.time()
sh = select(lambda p: True)
lines = hlr([s for _, s in sh], 'iso', hidden=False, exact=False)
pickle.dump({'lines': lines, 'secs': [], 'view': 'iso'}, open(os.path.join(CACHE, 'asm_iso.pkl'), 'wb'))
print('iso done', round(time.time()-t), flush=True)
