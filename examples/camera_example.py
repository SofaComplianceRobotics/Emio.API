#!/usr/bin/env -S uv run --script

import time
import logging
import os
import sys

sys.path.append(os.path.dirname(os.path.realpath(__file__))+'/..')
from emioapi import EmioCamera
from emioapi._logging_config import emiologger


def main(camera: EmioCamera):

    # emio.calibrate()  # calibrate the camera if needed

    while camera.is_running:
        try:
            camera.update() # update the camera frame and trackers

            print("-"*20)
            emiologger.info(f"Camera parameters: {camera.parameters}")
            emiologger.info(f"Camera show: {camera.show_frames}")
            emiologger.info(f"Camera tracking: {camera.track_markers}")
            emiologger.info(f"Camera compute point cloud: {camera.compute_point_cloud}")
            emiologger.info(f"Camera is running: {camera.is_running}")
            emiologger.info(f"Count tracker: {len(camera.trackers_pos)}")
            emiologger.info(f"Trackers positions: {camera.trackers_pos}")
            emiologger.info(f"Point cloud shape: {camera.point_cloud.shape}")
            emiologger.info(f"HSV Frame shape: {camera.hsv_frame.shape}")
            emiologger.info(f"Mask Frame shape: {camera.mask_frame.shape}")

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

        emiocamera = EmioCamera(show=True, track_markers=True, compute_point_cloud=True)
        emiocamera.fps = 30 # sets the fps to 30. Default is 60 and can only be one of 30. 60 or 90fps
        emiocamera.depth_max = 600 # sets the maximum depth to 600mm. Default is 430mm
        emiocamera.depth_min = 0 # sets the minimum depth to 0mm. Default is 2mm

        if emiocamera.open(): # This will open the first available Realsense camera

            emiologger.info(f"Emio camera {emiocamera.camera_serial} opened.")
            emiologger.info("Running main function...")
            main(emiocamera)

            emiologger.info("Main function completed.")
            emiologger.info("Closing Emio API...")

            emiocamera.close()

            emiologger.info("EMIO API closed.")
    except Exception as e:
        emiologger.exception(f"An error occurred: {e}")
