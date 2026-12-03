#!/usr/bin/env -S uv run --script

import time
import logging
import os
import sys

sys.path.append(os.path.dirname(os.path.realpath(__file__))+'/..')
from emioapi import EmioCamera
from emioapi._logging_config import emiologger


def main(emio: EmioCamera,emio2: EmioCamera):

    # emio.calibrate()  # calibrate the camera if needed

    while emio.is_running:
        try:
            emio.update() # update the camera frame and trackers
            emio2.update() # update the camera frame and trackers

            print("-"*20)
            emiologger.info(f"Count tracker: {len(emio.trackers_pos)},{len(emio2.trackers_pos)}")
            emiologger.info(f"Trackers positions: {emio.trackers_pos},{emio2.trackers_pos}")
            
        except KeyboardInterrupt:
            emiologger.info("Keyboard interrupt received.")
            break
        except Exception as e:
            emiologger.exception(f"Error during communication: {e}")
            break


if __name__ == "__main__":
    try:
        emiologger.info("Starting EMIO Camera test...")

        emiologger.info("List of available cameras\n"+str(EmioCamera.listCameras()))

        emiologger.info("Opening and configuring EMIO Camera...")

        emio = EmioCamera(show=True, track_markers=True, compute_point_cloud=True)
        emio.fps = 30 # sets the fps to 30. Default is 60 and can only be one of 30. 60 or 90fps
        emio.depth_max = 600 # sets the maximum depth to 600mm. Default is 430mm
        emio.depth_min = 0 # sets the minimum depth to 0mm. Default is 2mm


        emio2 = EmioCamera(show=False, track_markers=True, compute_point_cloud=True)
        emio2.fps = 30 # sets the fps to 30. Default is 60 and can only be one of 30. 60 or 90fps
        emio2.depth_max = 600 # sets the maximum depth to 600mm. Default is 430mm
        emio2.depth_min = 0 # sets the minimum depth to 0mm. Default is 2mm
        cameras = emio.listCameras()


        if emio.open(cameras[1]): # This will open the first available Realsense camera
            emiologger.info(f"Emio camera {emio.camera_serial} opened.")
            emiologger.info("Running main function...")
            emio2.open(cameras[0])
            emiologger.info(f"Emio camera {emio2.camera_serial} opened.")
            emiologger.info("Running main function...")
            
            main(emio,emio2)

            emiologger.info("Main function completed.")
            emiologger.info("Closing Emio API...")

            emio.close()

            emiologger.info("EMIO API closed.")
    except Exception as e:
        emiologger.exception(f"An error occurred: {e}")
