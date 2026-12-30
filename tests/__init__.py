import gc
import os

os.environ["SOFRA_OFFLINE"] = "1"  # no test reaches the internet
gc.disable()  # as the app does: Tk's things must not be thrown away in a helper thread
