import logging

from pythonjsonlogger import jsonlogger

from backend.app.settings import LOG_LEVEL


def setup_logging():
    root = logging.getLogger()
    root.setLevel(LOG_LEVEL)
    handler = logging.StreamHandler()
    handler.setFormatter(
        jsonlogger.JsonFormatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    root.handlers = [handler]

    # app logger
    app_logger = logging.getLogger("casino")
    app_logger.setLevel(LOG_LEVEL)

    return
