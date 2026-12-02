"""Standards and standing design rules.

Every number here is a decision, not a default. Change one and every part
that references it changes with it. Sources are in the comments; do not
invent a tolerance that isn't here.
"""

# --- O-ring grooves -------------------------------------------------------
# AS568 / BS1806 style gland dimensions for face-seal (radial squeeze on
# a static face). Values are for the standard cord and give ~20-25% squeeze.
# Gland depth for a static gland, sized for ~25% squeeze on the cord.
# 3.53mm cord -> 2.62mm depth -> 25.8% squeeze. Do not shallow these to
# "make it fit"; a shallow gland leaks and a deep one extrudes.
ORING_GROOVE_DEPTH_MM = {
    2.62: 1.95,   # -1xx series
    3.53: 2.62,   # -2xx series
    5.33: 3.95,   # -3xx series
}
ORING_GROOVE_WIDTH_MM = {
    2.62: 3.60,
    3.53: 4.80,
    5.33: 7.10,
}

# --- Wall thickness rules -------------------------------------------------
# Printed PETG-CF pressure housing, flooded design case, 100 m.
# Flooded = the shell does not resist pressure; it only resists handling,
# current load and the 15 bar test rig if sealed. Keep the two cases apart.
WALL_FLOODED_MIN_MM = 3.0
WALL_SEALED_MIN_MM = 6.0
WALL_SEALED_RECOMMENDED_MM = 8.0

# --- Bayonet ---------------------------------------------------------------
BAYONET_LUG_COUNT = 3
BAYONET_MIN_ENGAGEMENT_MM = 4.0     # axial overlap of lug in slot
BAYONET_MIN_WALL_MM = 3.0           # material outboard of the slot
BAYONET_TWIST_DEG = 15.0            # quarter-ish turn, printable
BAYONET_RAMP_DEG = 8.0              # lead-in ramp, degrees of arc

# --- Riser -----------------------------------------------------------------
RISER_MIN_ID_MM = 25.0
RISER_MAX_ID_MM = 60.0
RISER_MIN_FEED_RATIO = 0.55         # id of feed line / id of riser

# --- Print process (Bambu Neptune-class, 0.4 nozzle) ----------------------
NOZZLE_MM = 0.4
MIN_FEATURE_MM = 0.8                # 2 x nozzle, anything thinner tears
MIN_HOLE_MM = 2.0                   # below this, drill it instead
PETG_SHRINK_PCT = 0.4

# --- Deployment limits -----------------------------------------------------
DESIGN_DEPTH_FLOODED_M = 100.0
TEST_RIG_BAR = 15.0
BASALT_FIBRE_IS_STRUCTURAL = True   # fibre carries load; printed "basalt
                                    # Filamet" does not. See the 25 Nov finding.
