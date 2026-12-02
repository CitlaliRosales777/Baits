"""Verifica el alcance de las operaciones sin interrumpir el túnel público real."""
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('control', Path(__file__).resolve().parents[1] / 'demo-vps/control-publicacion.py')
control = importlib.util.module_from_spec(spec)
spec.loader.exec_module(control)


class ControlTests(unittest.TestCase):
    def state(self, active=True):
        return {'Services': {'tunnel': {'ActiveState': 'active' if active else 'inactive'},
            'api': {'ActiveState': 'active'}, 'web': {'ActiveState': 'active'}, 'mailer': {'ActiveState': 'active'}},
            'Url': 'https://prueba.trycloudflare.com' if active else None}

    def test_stop_only_own_tunnel(self):
        with patch.object(control, 'systemctl') as call, patch.object(control, 'snapshot', return_value=self.state(False)):
            self.assertTrue(control.execute('StopTunnel')['Succeeded'])
            call.assert_called_once_with('stop', 'tunnel')

    def test_start_never_restarts_existing_tunnel(self):
        with patch.object(control, 'systemctl') as call, patch.object(control, 'snapshot', return_value=self.state()), \
                patch.object(control, 'current_url', return_value='https://prueba.trycloudflare.com'), patch.object(control, 'unit_state'):
            control.execute('StartTunnel')
            self.assertEqual(call.call_args_list, [unittest.mock.call('start', x) for x in ('api', 'web', 'tunnel', 'sync')])

    def test_restarts_scoped_to_service(self):
        for action, key in [('RestartApi', 'api'), ('RestartWeb', 'web'), ('RestartMailer', 'mailer')]:
            with patch.object(control, 'systemctl') as call, patch.object(control, 'snapshot', return_value=self.state()):
                control.execute(action)
                call.assert_called_once_with('restart', key)

    def test_reject_unknown_actions_and_units(self):
        for action in ('reboot', 'StopMariaDB', 'stop nginx', ''):
            with self.assertRaises(ValueError):
                control.execute(action)
        with self.assertRaises(ValueError):
            control.systemctl('stop', 'nginx')

    def test_url_validation_and_stopped_tunnel(self):
        for value in ('http://prueba.trycloudflare.com', 'https://evil.test', 'https://a.trycloudflare.com/extra', None):
            self.assertFalse(control.valid_url(value))
        with patch.object(control.subprocess, 'check_output') as read:
            self.assertIsNone(control.current_url({'ActiveState': 'inactive'}))
            read.assert_not_called()

    def test_unhealthy_api_never_marks_ready(self):
        with patch.object(control, 'unit_state', return_value={'ActiveState': 'active'}), \
                patch.object(control, 'current_url', return_value='https://prueba.trycloudflare.com'), \
                patch.object(control, 'probe', side_effect=[True, False]):
            self.assertFalse(control.snapshot()['Ready'])


if __name__ == '__main__':
    unittest.main()
