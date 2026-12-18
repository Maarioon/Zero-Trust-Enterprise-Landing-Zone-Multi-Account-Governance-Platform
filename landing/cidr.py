"""Non-overlapping CIDR allocation for spoke VPCs."""
from __future__ import annotations

import ipaddress


class Allocator:
    def __init__(self, pool: str, prefix: int = 16):
        self.pool, self.prefix, self.taken = ipaddress.ip_network(pool), prefix, {}

    def reserve(self, name: str, cidr: str) -> None:
        net = ipaddress.ip_network(cidr)
        for other, n in self.taken.items():
            if net.overlaps(n):
                raise ValueError(f"{cidr} overlaps {other} ({n})")
        self.taken[name] = net

    def allocate(self, name: str) -> str:
        for cand in self.pool.subnets(new_prefix=self.prefix):
            if not any(cand.overlaps(n) for n in self.taken.values()):
                self.taken[name] = cand
                return str(cand)
        raise RuntimeError("pool exhausted")
