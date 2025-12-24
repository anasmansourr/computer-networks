#!/usr/bin/env python3
"""
Client main: starts network client and GUI (unless --nogui).
"""
import argparse
from client.network_client import NetworkClient
from client.game_gui import GridGUI
import threading, time

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--player", type=int, default=1, help="Player ID")
    parser.add_argument("--server", type=str, default="127.0.0.1:12000", help="Server host:port")
    parser.add_argument("--nogui", action="store_true", help="Run without GUI (headless)")
    args = parser.parse_args()

    host, port = args.server.split(":")
    port = int(port)
    net = NetworkClient(player_id=args.player, server_addr=(host, port))
    net.start()

    if args.nogui:
        print("[Client] Running headless. Sending random inputs.")
        try:
            while True:
                import random
                time.sleep(2 + random.random()*3)
                cell = random.randint(0, 20*20 - 1)
                net.send_input(cell)
        except KeyboardInterrupt:
            net.stop()
    else:
        gui = GridGUI(network_client=net, player_id=args.player)
        try:
            gui.run()  # this blocks until closed
        finally:
            net.stop()

if __name__ == "__main__":
    main()
