"""
Simple client manager mapping UDP addr -> client id.
"""
from typing import Dict, Tuple, Iterator

class ClientManager:
    def __init__(self):
        self.addr2id = {}
        self._next = 1

    def register(self, addr: Tuple[str, int]) -> int:
        if addr in self.addr2id:
            return self.addr2id[addr]
        cid = self._next
        self._next += 1
        self.addr2id[addr] = cid
        return cid

    def all_clients(self) -> Iterator[Tuple[Tuple[str,int], int]]:
        for addr, cid in list(self.addr2id.items()):
            yield addr, cid

    def remove(self, addr: Tuple[str, int]):
        self.addr2id.pop(addr, None)
