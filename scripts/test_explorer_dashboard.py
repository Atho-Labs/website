"""Bounded dashboard fan-out: one shared load, four parallel public node reads."""
import threading
import unittest
from server.explorer_gateway import Gateway, APIError


class Node:
    def __init__(self):
        self.barrier = threading.Barrier(4)
        self.calls = []
    def get(self, path):
        self.calls.append(path)
        self.barrier.wait(timeout=3)
        return {'blocks': [], 'transactions': [], 'transaction_count': 0}


class Index:
    def analytics(self): return {'profiles': {}}
    def series(self, days): return {'points': []}
    def transactions(self, *args): return {'items': []}


class DashboardTests(unittest.TestCase):
    def test_parallel_bounded_and_coalesced(self):
        node = Node()
        gateway = Gateway(node, Index())
        try:
            first = gateway.get('/explorer/dashboard', {})
            second = gateway.get('/explorer/dashboard', {})
            self.assertIs(first, second)
            self.assertEqual(len(node.calls), 4)
            self.assertEqual(first['blocks'], [])
            self.assertEqual(first['analytics']['profiles'], {})
        finally:
            gateway.dashboard_workers.shutdown(wait=True)

    def test_errors_remain_errors(self):
        node = Node()
        def fail(path): raise APIError(503, 'node_busy')
        node.get = fail
        gateway = Gateway(node, Index())
        try:
            with self.assertRaises(APIError): gateway.get('/explorer/dashboard', {})
            self.assertNotIn('dashboard', gateway.snapshots)
        finally:
            gateway.dashboard_workers.shutdown(wait=True)


if __name__ == '__main__': unittest.main()
