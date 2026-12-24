import time

from agent.config import POLL_INTERVAL

def main():
    print("Desktop Agent started")

    try:
        while True:

            print("Agent is running")
            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        print("Desktop Agent stopped")


if __name__ == "__main__":
    main()
