"""Official physical template labels from the N5 Wiki template illustration.

Physical sizes are independent of the game's 2.5 cm per inch convention.
The General Rules record projects these same values with its source citations.
"""

from typing import Final

CIRCULAR_TEMPLATE_DIAMETER_MM: Final = 120
CIRCULAR_TEMPLATE_DIAMETER_INCH_LABEL: Final = 4.7
CIRCULAR_TEMPLATE_DIAMETER_CM: Final = CIRCULAR_TEMPLATE_DIAMETER_MM / 10
CIRCULAR_TEMPLATE_RADIUS_INCHES: Final = CIRCULAR_TEMPLATE_DIAMETER_MM / (2 * 25.4)
CIRCULAR_TEMPLATE_REF: Final = "circular-template"
