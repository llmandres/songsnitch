import os

__version__ = "1.1.0"

# OpenBLAS reserves memory per thread; must be set before numpy is imported
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
