"""Start the bundled application on a private loopback port owned by this process."""
import socket
import sys
import threading

import uvicorn


def main():
    sys.stderr.reconfigure(encoding="utf-8")
    config = uvicorn.Config("main:app", host="127.0.0.1", access_log=False, log_level="warning")
    server = uvicorn.Server(config)

    def wait_for_window():
        sys.stdin.buffer.readline()
        server.should_exit = True

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        threading.Thread(target=wait_for_window, daemon=True).start()
        print(listener.getsockname()[1], flush=True)
        server.run(sockets=[listener])


if __name__ == "__main__":
    main()
