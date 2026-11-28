import numpy as np
from src.filters import RLSFilter
# Mock data
N = 61440
d = np.random.randn(N) * 0.1
x = np.random.randn(N) * 0.1

rls = RLSFilter(filter_order=32, forgetting_factor=0.999)
e, y = rls.filter(d, x)
print("Max e with lam=0.999:", np.max(np.abs(e)))

rls2 = RLSFilter(filter_order=32, forgetting_factor=1.0)
e2, y2 = rls2.filter(d, x)
print("Max e with lam=1.0:", np.max(np.abs(e2)))
