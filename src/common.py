"""Shared settings and Earth Engine set-up for the Quetta subsidence study."""
import os
import sys

# Folder holding the author's Earth Engine service-account set-up; replace init() with your own ee.Initialize().
FLOOD_MAP = os.environ.get("EE_SETUP_DIR", os.path.expanduser("~/OneDrive/Desktop/Flood map"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX = [66.85, 30.00, 67.25, 30.40]  # lon_min, lat_min, lon_max, lat_max: Quetta valley
FRAMES = ["042A_05933_131313", "151D_06038_131313"]


def init():
    sys.path.insert(0, FLOOD_MAP + "/backend")
    from dotenv import load_dotenv
    load_dotenv(FLOOD_MAP + "/backend/.env")
    load_dotenv(FLOOD_MAP + "/.env")
    cwd = os.getcwd()
    os.chdir(FLOOD_MAP + "/backend")  # the key path in .env is relative to the backend
    from gee_layers import init_ee
    init_ee()
    os.chdir(cwd)
    import ee
    return ee
