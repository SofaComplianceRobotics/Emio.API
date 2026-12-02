#!/usr/bin/env -S uv run --script

import time
import logging
import os
import sys

sys.path.append(os.path.dirname(os.path.realpath(__file__))+'/..')
from emioapi import EmioMotors
from emioapi._logging_config import emiologger

def main(emio: EmioMotors, loops=1):

    initial_pos_pulse = [0] * 4
    emio.max_velocity = [1000] * 4
    emiologger.info(f"Initial position in rad: {initial_pos_pulse}")
    emio.angles = initial_pos_pulse
    time.sleep(1)
    emio.printStatus()


    for i in range(loops):
        new_pos = [((2*3.14)*((i+1)%8)/8)] * 4
        print("-"*20)
        emiologger.info(f"new_pos {new_pos}")
        try:
            if emio.is_connected:
                emio.angles = new_pos
                time.sleep(1)
                emio.printStatus()
            else:
                emio.open()
        except Exception as e:
            emiologger.error(f"Error during communication: {e}")
            emio.close()
            emio.open()


if __name__ == "__main__":
    emio_motors = None
    try:
        emiologger.info("Starting EMIO API test...")
        emiologger.info("Opening and configuring EMIO API...")
        
        emio_motors = EmioMotors()
        
        if emio_motors.open(): 
            
            emio_motors.printStatus()

            emiologger.info("Emio motors opened and configured.")
            emiologger.info("Running main function...")
            main(emio_motors, 15)

            emiologger.info("Main function completed.")
            emiologger.info("Closing Emio motor connection...")

            emio_motors.close()
            emiologger.info("Emio connection closed.")
    except Exception as e:
        emiologger.exception(f"An error occurred: {e}")
        if emio_motors:
            emio_motors.close()