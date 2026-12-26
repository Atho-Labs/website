"""Signature usage follows spent profiles; rewards/unknowns cannot inflate it."""
import unittest
from server.explorer_gateway import spending_profile


class ProfileTests(unittest.TestCase):
    def test_spending_profiles(self):
        for families, expected in [({'lattice'}, 'lattice'), ({'hash'}, 'hash'),
                                   ({'hash', 'lattice'}, 'mixed'), (set(), 'unknown'),
                                   ({'unknown'}, 'unknown'), ({'unknown', 'hash'}, 'unknown'),
                                   ({'unknown', 'hash', 'lattice'}, 'unknown')]:
            with self.subTest(families=families):
                self.assertEqual(spending_profile(families), expected)

    def test_rewards_are_never_signature_usage(self):
        for families in (set(), {'lattice'}, {'hash'}, {'hash', 'lattice'}):
            self.assertEqual(spending_profile(families, True), 'coinbase')


if __name__ == '__main__':
    unittest.main()
