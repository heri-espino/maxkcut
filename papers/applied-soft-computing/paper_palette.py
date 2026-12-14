"""Publication palette requested by the authors; immutable AwesomeFigures source."""
import awesomefigures as af
from matplotlib.colors import to_hex
import numpy as np

AWESOMEFIGURES_COMMIT="d673decd59132094d0763c9e22d4fd6098ff6def"
HUES=(79,204,319,144,19,264)
af.register_palette("paper_palette",hues=HUES,ratio=1.4,start_luminance=0.66,
                    chroma=0.35,markers=["None"]*6,linestyles=["-"]*6,overwrite=True)
SCHEME=af.plot_scheme("paper_palette",alpha=.8,background="#ffffff",preserve_apparent=True)
# Freeze the apparent sRGB colors over the white paper background. This avoids
# double-applying alpha when bands and scatter points have their own opacity.
COLORS=tuple(to_hex(np.asarray(s["color"][:3])*s["color"][3]+(1-s["color"][3])) for s in SCHEME)
STYLES=("-",)*6
assert len(set(COLORS))==6
