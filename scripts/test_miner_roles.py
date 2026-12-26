"""Miner role gates are tested without starting native miners or using keys."""
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class MinerRoleTests(unittest.TestCase):
    def test_only_the_two_intended_hosts_are_mining_roles(self):
        config = runpy.run_path(str(ROOT / 'server/install_mainnet.py'))
        self.assertEqual({ip for ip, role in config['HOSTS'].items() if role in config['MINER_ROLES']},
                         {'74.208.148.79', '18.226.188.182'})

    def test_missing_and_full_node_roles_cannot_execute_a_miner(self):
        module = runpy.run_path(str(ROOT / 'server/run-miner.py'))
        main = module['main']
        with tempfile.TemporaryDirectory() as folder:
            role = Path(folder) / 'role'
            main.__globals__['ROLE'] = role
            with patch.object(os, 'execv') as execute:
                for value in (None, 'full-node', 'explorer', 'unknown'):
                    if value is not None:
                        role.write_text(value + '\n')
                    with self.assertRaisesRegex(SystemExit, 'server role'):
                        main()
                execute.assert_not_called()

    def test_miner_roles_still_require_explicit_approval(self):
        module = runpy.run_path(str(ROOT / 'server/run-miner.py'))
        main = module['main']
        with tempfile.TemporaryDirectory() as folder:
            role = Path(folder) / 'role'
            main.__globals__['ROLE'] = role
            main.__globals__['APPROVAL'] = Path(folder) / 'no-approval'
            for value in ('dedicated-miner', 'full-node-miner'):
                role.write_text(value + '\n')
                with self.assertRaisesRegex(SystemExit, 'approval'):
                    main()

    def test_approved_miners_keep_the_explicit_cpu_budget_and_address_order(self):
        for value, budget in (('dedicated-miner', 4), ('full-node-miner', 1)):
            with self.subTest(role=value), tempfile.TemporaryDirectory() as folder:
                main = runpy.run_path(str(ROOT / 'server/run-miner.py'))['main']
                values = {'ROLE': value + '\n', 'APPROVAL': 'approved\n',
                          'CORES': str(budget) + '\n',
                          'ADDRESSES': 'A' + '2' * 52 + '\nA' + '3' * 52 + '\n'}
                for name, content in values.items():
                    path = Path(folder) / name
                    path.write_text(content)
                    main.__globals__[name] = path
                with patch.object(os, 'cpu_count', return_value=4), patch.object(os, 'execv') as execute:
                    main()
                program, command = execute.call_args.args
                self.assertEqual(program, '/opt/atho-mainnet/bin/atho-mine')
                self.assertEqual(command[command.index('--cores') + 1], str(budget))
                self.assertEqual(command[command.index('--reward-addresses') + 1],
                                 'A' + '2' * 52 + ',A' + '3' * 52)
                self.assertIn('--loop', command)


if __name__ == '__main__':
    unittest.main()
