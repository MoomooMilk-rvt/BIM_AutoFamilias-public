import sys
from pathlib import Path


MOTOR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MOTOR))
sys.path.insert(0, str(MOTOR.parent / "mi_extension.extension" / "lib"))
