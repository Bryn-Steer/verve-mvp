import logging
import os
import time

from worker.queue_consumer import poll_once

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("verve.worker")


def main() -> None:
    wait_seconds = int(os.environ.get("WORKER_POLL_WAIT_SECONDS", "20"))
    max_messages = int(os.environ.get("WORKER_MAX_MESSAGES", "1"))
    run_once = os.environ.get("WORKER_ONCE", "").lower() in ("1", "true", "yes")

    logger.info("Verve AI worker started (poll wait=%ss)", wait_seconds)

    while True:
        try:
            count = poll_once(wait_seconds=wait_seconds, max_messages=max_messages)
            if count:
                logger.info("Processed %s message(s)", count)
        except Exception:
            logger.exception("Poll cycle error")

        if run_once:
            break
        time.sleep(1)


if __name__ == "__main__":
    main()
