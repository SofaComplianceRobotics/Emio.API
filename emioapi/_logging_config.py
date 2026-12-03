import logging
import sys
# based on https://docs.python.org/3/howto/logging-cookbook.html

emiologger = logging.getLogger('emioapi_logger')
emiologger.setLevel(logging.INFO)

if not emiologger.handlers:
    # Prevent multiple handlers if the logger is configured multiple times
    # Create a console handler to log to the console
    ch = logging.StreamHandler()
    ch.setLevel(logging.NOTSET) #  won’t filter records separately, and users can control output with just logger.setLevel(...)

    # Define log format
    FORMAT = "[%(levelname)s]\t[%(filename)s:%(lineno)s - %(funcName)s() ] %(message)s"
    formatter = logging.Formatter(FORMAT)
    ch.setFormatter(formatter)

    ch.flush = sys.stdout.flush
    emiologger.addHandler(ch)


def set_log_level(level: int) -> None:
    emiologger.setLevel(level)
    for handler in emiologger.handlers:
        handler.setLevel(level)