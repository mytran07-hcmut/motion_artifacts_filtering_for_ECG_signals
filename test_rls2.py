import numpy as np
from src.filters import RLSFilter
# Mock data
N = 61440
d = np.random.randn(N) * 0.1
x = np.random.randn(N) * 0.1

for lam in [0.9999, 0.99999, 1.0]:
    rls = RLSFilter(filter_order=32, forgetting_factor=lam)
    e, y = rls.filter(d, x)
    print(f"Max e with lam={lam}:", np.max(np.abs(e)))
