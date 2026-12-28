"""Exercise theme changes without D-Bus or the user's desktop."""
import configparser
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
BACKEND = runpy.run_path(str(ROOT / 'home/.local/bin/niri-gtk-theme-sync'))


class GtkSyncTests(unittest.TestCase):
    def test_dark_light_dark_preserves_other_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for version in (3, 4):
                gtk = directory / f'gtk-{version}.0'
                gtk.mkdir()
                (gtk / 'settings.ini').write_text(
                    '[Settings]\ngtk-font-name=Ubuntu Sans 11\ngtk-cursor-theme-name=Yaru\n'
                    '[Other]\nkeep=yes\n')
            for mode in ('dark', 'light', 'dark'):
                BACKEND['sync_files'](directory, mode)
                for version in (3, 4):
                    path = directory / f'gtk-{version}.0/settings.ini'
                    settings = configparser.ConfigParser()
                    settings.read(path)
                    self.assertEqual(settings['Settings'].getboolean(
                        'gtk-application-prefer-dark-theme'), mode == 'dark')
                    self.assertEqual(settings['Settings']['gtk-font-name'], 'Ubuntu Sans 11')
                    self.assertEqual(settings['Settings']['gtk-cursor-theme-name'], 'Yaru')
                    self.assertEqual(settings['Other']['keep'], 'yes')
                    if version == 3:
                        self.assertEqual(settings['Settings']['gtk-theme-name'],
                            'adw-gtk3-dark' if mode == 'dark' else 'adw-gtk3')

    def test_profile_restoration_keeps_palette_without_write_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            BACKEND['sync_files'](directory, 'dark')
            path = directory / 'gtk-3.0/gtk.css'
            path.write_text('@import url("noctalia.css");\n/* Custom rule */\n' + BACKEND['ALIASES'])
            BACKEND['sync_files'](directory, 'dark', 'ricing-live-a')
            before = {p: (p.read_bytes(), p.stat().st_mtime_ns)
                      for p in directory.glob('gtk-*/*')}
            BACKEND['sync_files'](directory, 'dark', 'ricing-live-a')
            self.assertEqual(before, {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in before})
            self.assertIn('/* Custom rule */', path.read_text())
            self.assertNotIn(BACKEND['ALIASES'], path.read_text())
            self.assertEqual(path.read_text().count('noctalia.css'), 1)

    def test_palette_lives_in_reloadable_theme_and_keeps_only_two_slots(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            base = home / '.local/share/themes/adw-gtk3-dark/gtk-3.0'
            base.mkdir(parents=True)
            (base / 'gtk.css').write_text('window { color: @window_fg_color; }')
            for target, color in [('ricing-live-a', '#102030'),
                                  ('ricing-live-b', '#302010'),
                                  ('ricing-live-a', '#103020')]:
                css = '@define-color window_bg_color ' + color + ';\n'
                directory = BACKEND['build_live_theme'](home, target, 'dark',
                    [css, css + ':root { --window-bg-color: ' + color + '; }'])
                for version in (3, 4):
                    content = (directory / f'gtk-{version}.0/gtk.css').read_text()
                    self.assertIn(color, content)
                    self.assertIn(BACKEND['ALIASES'], content)
                    self.assertNotIn(':root', content)
            self.assertEqual(len(list((home / '.local/share/themes').glob('ricing-live-*'))), 2)

    def test_auto_uses_rendered_palette(self):
        resolve = BACKEND['effective_mode']
        self.assertEqual(resolve('auto', '@define-color window_bg_color #1b221b;'), 'dark')
        self.assertEqual(resolve('auto', '@define-color window_bg_color #f2f3f2;'), 'light')
        self.assertEqual(resolve('dark', ''), 'dark')
        with self.assertRaises(ValueError):
            resolve('auto', '')

    def test_palette_changes_do_not_switch_gtk_provider(self):
        backend = runpy.run_path(str(ROOT / 'home/.local/bin/niri-gtk-theme-sync'))
        scope = backend['reload'].__globals__
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            config = home / '.config/niri-session'
            state = home / '.local/state/noctalia/settings.toml'
            state.parent.mkdir(parents=True)
            state.write_text('[theme]\nmode="dark"\n')
            base = home / '.local/share/themes/adw-gtk3-dark/gtk-3.0'
            base.mkdir(parents=True)
            (base / 'gtk.css').write_text('')
            settings = Mock()
            selected = {'gtk-theme': 'adw-gtk3-dark'}
            settings.get_string.side_effect = lambda key: selected[key]
            settings.set_string.side_effect = lambda key, value: selected.update({key: value})
            scope.update(config=config, settings=settings,
                         Gio=SimpleNamespace(Settings=SimpleNamespace(sync=lambda: None)))
            with patch.object(Path, 'home', return_value=home):
                def apply(color):
                    for version in (3, 4):
                        gtk = config / f'gtk-{version}.0'
                        gtk.mkdir(parents=True, exist_ok=True)
                        (gtk / 'noctalia.css').write_text(
                            '@define-color window_bg_color ' + color + ';\n')
                    backend['reload']()
                apply('#102030')
                self.assertEqual(selected['gtk-theme'], 'adw-gtk3-dark')
                settings.reset_mock()
                backend['reload']()
                settings.set_string.assert_not_called()
                apply('#302010')
                self.assertEqual(selected['gtk-theme'], 'adw-gtk3-dark')
                apply('#102030')
                self.assertEqual(selected['gtk-theme'], 'adw-gtk3-dark')
                self.assertFalse(any(call.args[0] == 'gtk-theme' for call in settings.set_string.call_args_list))


if __name__ == '__main__':
    unittest.main()
