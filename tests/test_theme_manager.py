"""Pruebas aisladas: nunca escriben ni aplican el escritorio del usuario."""
import copy
import json
from pathlib import Path
import runpy
import tempfile
import tomllib
import unittest
from unittest.mock import Mock, patch
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


class ThemeManagerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.home = Path(self.temporary.name)
        self.backend = runpy.run_path(str(ROOT / 'home/.local/bin/ricing-profiles'))['main'].__globals__
        self.backend['HOME_DIR'] = self.home
        self.backend['STATE'] = self.home / '.local/state/ricing-profiles/catalog.json'
        self.photo = self.home / 'foto con espacios.png'
        Image.new('RGB', (640, 320), 'teal').save(self.photo)
        settings = {
            'config_version': 15, 'theme': {'source': 'wallpaper', 'mode': 'dark', 'custom_palette': ''},
            'dock': {'icon_size': 32, 'pinned_apps': ['mi-app'], 'position': 'left',
                     'show_dots': False, 'auto_hide': True, 'reserve_space': False},
            'shell': {'lang': 'es', 'font_family': 'Ubuntu Sans'},
            'bar': {'order': ['principal'], 'principal': {'radius': 30, 'position': 'top', 'margin_edge': 10,
                                                        'start': ['clock'], 'center': [], 'end': ['battery']}},
            'lockscreen': {'widgets': [{'x': 4, 'y': 5}], 'clock': 'manual'},
            'location': {'address': 'valor ajeno a temas'},
            'wallpaper': {'default': {'path': str(self.photo)},
                          'monitors': {'eDP-1': {'path': str(self.photo)}}},
        }
        self.backend['atomic_write'](self.home / self.backend['NOCTALIA_STATE'],
                                      self.backend['dump_settings'](settings))
        self.original_settings = settings
        for name, text in [('.config/niri/config.kdl', 'include "ricing-windows.kdl"\n'),
                            ('.config/niri/ricing-windows.kdl', 'layout { gaps 12; }\n')]:
            self.backend['atomic_write'](self.home / name, text)
        self.real_connected_outputs = self.backend['connected_outputs']
        self.backend['connected_outputs'] = lambda: {'eDP-1'}
        self.calls = []
        self.backend['runtime'] = lambda *args: self.calls.append(args)
        self.backend['SETTLE_DELAY'] = 0
        self.catalog = self.backend['load_catalog']()

    def tearDown(self):
        self.temporary.cleanup()

    def test_active_colors_read_noctalia_instead_of_old_snapshot(self):
        profile = self.catalog['profiles'][self.catalog['active']]
        profile['snapshot']['palette']['dark']['mSurface'] = '#123456'
        # export full omits the dynamic wallpaper default; use the actual state path.
        self.backend['read_effective_settings'] = lambda: {'theme': self.original_settings['theme']}
        expected = self.backend['noctalia_colors'](self.original_settings)
        actual = self.backend['profile_colors'](profile, active=True)
        self.assertEqual(actual, expected)
        self.assertNotEqual(actual['dark']['mSurface'], '#123456')

    def test_palette_reader_never_uses_unselected_liquid_glass_palette(self):
        profile = copy.deepcopy(self.catalog['profiles'][self.catalog['active']])
        palette = self.backend['profile_colors'](profile)
        profile['snapshot'].pop('palette', None)
        profile['snapshot']['noctalia']['theme'].update(source='custom', custom_palette='elegida')
        wrong = copy.deepcopy(palette)
        wrong['dark']['mPrimary'] = '#123456'
        files = profile['snapshot']['files']
        files['.config/niri-session/noctalia/palettes/ricing-liquid-glass.json'] = json.dumps(wrong)
        files['.config/niri-session/noctalia/palettes/elegida.json'] = json.dumps(palette)
        self.assertEqual(self.backend['profile_colors'](profile), palette)

    def test_missing_palette_has_no_invented_fallback(self):
        profile = copy.deepcopy(self.catalog['profiles'][self.catalog['active']])
        profile['snapshot'].pop('palette', None)
        profile['wallpapers']['default'] = str(self.home / 'ausente.png')
        with self.assertRaisesRegex(ValueError, 'fondo'):
            self.backend['profile_colors'](profile)

    def test_manual_palette_is_staged_per_theme_and_renders_native_apps(self):
        pid = self.backend['create_profile'](self.catalog, 'Paleta personal')
        original = copy.deepcopy(self.catalog['profiles'][self.catalog['active']])
        desktop = (self.home / self.backend['NOCTALIA_STATE']).read_text()
        palette = self.backend['profile_colors'](self.catalog['profiles'][pid])
        palette['dark']['mSurface'] = '#123456'
        palette['dark']['mPrimary'] = '#abcdef'
        self.backend['save_profile_colors'](self.catalog, pid, palette, {'color': '#FFEEDD'})
        profile = self.catalog['profiles'][pid]
        self.assertEqual(self.catalog['profiles'][self.catalog['active']], original)
        self.assertEqual((self.home / self.backend['NOCTALIA_STATE']).read_text(), desktop)
        self.assertEqual(self.calls, [])
        files = profile['snapshot']['files']
        self.assertIn('#123456', files['.config/niri-session/gtk-4.0/noctalia.css'].lower())
        terminal = tomllib.loads(files['.config/niri-session/alacritty/themes/noctalia.toml'])
        self.assertEqual(terminal['colors']['primary']['background'].lower(), '#123456')
        self.assertEqual(self.backend['profile_colors'](profile)['dark']['mPrimary'], '#ABCDEF')
        self.backend['apply_profile'](self.catalog, pid)
        self.assertEqual(self.backend['read_settings']()['theme']['custom_palette'], 'ricing-manual')
        self.assertEqual(self.backend['read_settings']()['bar']['principal']['color'], '#FFEEDD')
        self.assertFalse(profile['colors_pending'])
        self.backend['apply_profile'](self.catalog, 'liquid-clear')
        self.assertEqual(self.backend['read_settings']()['theme'], self.original_settings['theme'])
        self.assertEqual(self.backend['read_settings']()['bar'], self.original_settings['bar'])

    def test_invalid_manual_color_cannot_mutate_catalog_or_desktop(self):
        pid = self.catalog['active']
        previous = copy.deepcopy(self.catalog)
        palette = self.backend['profile_colors'](self.catalog['profiles'][pid])
        palette['dark']['mSurface'] = '#123;bad'
        with self.assertRaises(ValueError):
            self.backend['save_profile_colors'](self.catalog, pid, palette, {})
        self.assertEqual(previous, self.catalog)
        self.assertEqual(self.calls, [])

    def test_pending_active_palette_survives_switching_before_apply(self):
        pid = self.catalog['active']
        other = self.backend['create_profile'](self.catalog, 'Otro')
        palette = self.backend['profile_colors'](self.catalog['profiles'][pid])
        palette['dark']['mPrimary'] = '#CD1234'
        self.backend['save_profile_colors'](self.catalog, pid, palette, {})
        expected = copy.deepcopy(self.catalog['profiles'][pid]['snapshot'])
        self.backend['apply_profile'](self.catalog, other)
        self.assertEqual(self.catalog['profiles'][pid]['snapshot'], expected)
        self.backend['apply_profile'](self.catalog, pid)
        self.assertEqual(self.backend['profile_colors'](self.catalog['profiles'][pid])['dark']['mPrimary'], '#CD1234')

    def test_failed_palette_catalog_save_restores_previous_profile(self):
        pid = self.catalog['active']
        previous = copy.deepcopy(self.catalog)
        palette = self.backend['profile_colors'](self.catalog['profiles'][pid])
        original = self.backend['save_catalog']
        self.backend['save_catalog'] = Mock(side_effect=OSError('sin espacio'))
        try:
            with self.assertRaises(OSError):
                self.backend['save_profile_colors'](self.catalog, pid, palette, {})
        finally:
            self.backend['save_catalog'] = original
        self.assertEqual(self.catalog, previous)

    def test_creation_and_migration_preserve_names_and_originals(self):
        self.catalog['profiles'][self.catalog['active']]['name'] = 'Base personal'
        self.backend['save_catalog'](self.catalog)
        self.assertEqual(self.backend['load_catalog']()['profiles']['liquid-clear']['name'], 'Base personal')
        new = self.backend['create_profile'](self.catalog, 'Mi tema / 🌙')
        self.assertEqual(self.catalog['profiles'][new]['name'], 'Mi tema / 🌙')
        wallpaper = Path(self.catalog['profiles'][new]['wallpaper'])
        self.assertNotEqual(wallpaper, self.photo)
        self.photo.unlink()
        self.assertTrue(wallpaper.is_file())

    def test_wallpaper_and_override_icons_are_circular(self):
        profile = self.catalog['profiles'][self.catalog['active']]
        icon = self.backend['circular_icon'](profile['wallpaper'])
        with Image.open(icon) as image:
            self.assertEqual(image.size, (256, 256))
            self.assertEqual(image.getpixel((0, 0))[3], 0)
            self.assertEqual(image.getpixel((128, 128))[3], 255)
            self.assertEqual(image.getpixel((244, 128))[3], 255)
        self.assertEqual(self.backend['profile_icon'](profile), icon)
        self.backend['update_image'](self.catalog, self.catalog['active'], self.photo, 'custom')
        self.assertEqual(profile['icon_source'], 'custom')
        self.backend['use_wallpaper_icon'](self.catalog, self.catalog['active'])
        self.assertEqual(profile['icon_source'], 'wallpaper')

    def test_new_theme_inherits_material_without_changing_base(self):
        self.catalog['profiles']['liquid-clear']['material'] = 'liquid-glass'
        new = self.backend['create_profile'](self.catalog, 'Vidrio propio')
        self.assertEqual(self.catalog['profiles'][new]['material'], 'liquid-glass')

    def test_material_templates_are_captured_and_restored_per_profile(self):
        name = '.config/niri-session/noctalia/templates/ricing-shadow.kdl'
        path = self.home / name
        self.backend['atomic_write'](path, '// base template')
        self.catalog = self.backend['load_catalog']()
        self.assertEqual(self.catalog['profiles']['liquid-clear']['snapshot']['files'][name], '// base template')
        new = self.backend['create_profile'](self.catalog, 'Vidrio')
        self.catalog['profiles'][new]['snapshot']['files'][name] = '// glass template'
        self.backend['apply_profile'](self.catalog, new)
        self.assertEqual(path.read_text(), '// glass template')
        self.backend['apply_profile'](self.catalog, 'liquid-clear')
        self.assertEqual(path.read_text(), '// base template')

    def test_layout_and_app_palette_are_reversible_per_profile(self):
        new = self.backend['create_profile'](self.catalog, 'macOS')
        patch = self.catalog['profiles'][new]['snapshot']['noctalia']
        patch['dock'].update(position='bottom', show_dots=True)
        patch['bar']['principal'].update(start=['session', 'active_window'],
                                          end=['control-center', 'clock'], margin_edge=0)
        patch['theme'].update(source='custom', custom_palette='ricing-liquid-glass')
        self.backend['apply_profile'](self.catalog, new)
        settings = self.backend['read_settings']()
        self.assertEqual(settings['dock']['position'], 'bottom')
        self.assertTrue(settings['dock']['show_dots'])
        self.assertEqual(settings['bar']['principal']['start'], ['session', 'active_window'])
        self.assertEqual(settings['theme']['custom_palette'], 'ricing-liquid-glass')
        self.backend['apply_profile'](self.catalog, 'liquid-clear')
        restored = self.backend['read_settings']()
        self.assertEqual(restored['dock'], self.original_settings['dock'])
        self.assertEqual(restored['bar'], self.original_settings['bar'])
        self.assertEqual(restored['theme'], self.original_settings['theme'])
        self.assertEqual(restored['lockscreen'], self.original_settings['lockscreen'])

    def test_extra_bar_belongs_only_to_its_profile(self):
        new = self.backend['create_profile'](self.catalog, 'Dos barras')
        bars = self.catalog['profiles'][new]['snapshot']['noctalia']['bar']
        bars['lateral'] = {'position': 'left', 'enabled': True, 'start': ['clock']}
        for _ in range(2):  # Ida y vuelta: la barra vuelve al regresar al tema.
            self.backend['apply_profile'](self.catalog, new)
            live = self.backend['read_settings']()['bar']
            self.assertEqual(live['order'], ['principal', 'lateral'])
            self.assertEqual(live['lateral'], bars['lateral'])
            self.backend['apply_profile'](self.catalog, 'liquid-clear')
            self.assertEqual(self.backend['read_settings']()['bar'], self.original_settings['bar'])

    def test_legacy_scope_migration_preserves_saved_values(self):
        self.catalog['scope_version'] = 1
        legacy = self.catalog['profiles']['liquid-clear']['snapshot']['noctalia']
        legacy['dock'].pop('position')
        legacy['bar']['principal'].pop('start')
        legacy['dock']['icon_size'] = 24
        self.backend['save_catalog'](self.catalog)
        migrated = self.backend['load_catalog']()['profiles']['liquid-clear']['snapshot']['noctalia']
        self.assertEqual(migrated['dock']['icon_size'], 24)
        self.assertEqual(migrated['dock']['position'], 'left')
        self.assertEqual(migrated['bar']['principal']['start'], ['clock'])

    def test_invalid_image_does_not_replace_profile(self):
        invalid = self.home / 'invalid.png'
        invalid.write_text('not an image')
        before = copy.deepcopy(self.catalog)
        with self.assertRaises(OSError):
            self.backend['update_image'](self.catalog, self.catalog['active'], invalid)
        self.assertEqual(self.catalog, before)

    def test_delete_archives_inactive_theme_but_preserves_resources(self):
        new = self.backend['create_profile'](self.catalog, 'Temporal')
        wallpaper = Path(self.catalog['profiles'][new]['wallpaper'])
        self.backend['delete_profile'](self.catalog, new)
        self.assertNotIn(new, self.catalog['profiles'])
        self.assertTrue(wallpaper.is_file())
        self.assertTrue(self.photo.is_file())
        self.assertEqual(len(list((self.backend['STATE'].parent / 'trash').glob('*.json'))), 1)
        with self.assertRaises(ValueError):
            self.backend['delete_profile'](self.catalog, self.catalog['active'])

    def test_apply_changes_aesthetics_preserving_functional_settings(self):
        new = self.backend['create_profile'](self.catalog, 'Alternativo')
        self.catalog['profiles'][new]['snapshot']['noctalia']['dock']['icon_size'] = 48
        self.catalog['profiles'][new]['snapshot']['files']['.config/niri/ricing-windows.kdl'] = 'layout { gaps 24; }\n'
        self.backend['apply_profile'](self.catalog, new)
        actual = self.backend['read_settings']()
        self.assertEqual(actual['dock']['icon_size'], 48)
        self.assertEqual(actual['dock']['pinned_apps'], ['mi-app'])
        for root in ('lockscreen', 'location', 'wallpaper'):
            self.assertEqual(actual[root], self.original_settings[root])
        self.assertEqual(actual['bar']['principal']['start'], ['clock'])
        self.assertEqual(actual['shell']['lang'], 'es')
        self.assertEqual(self.catalog['active'], new)
        self.assertIn(('config-reload',), self.calls)
        self.assertNotIn('location', self.catalog['profiles'][new]['snapshot']['noctalia'])

    def test_runtime_failure_restores_files_and_catalog(self):
        new = self.backend['create_profile'](self.catalog, 'Alternativo')
        before_catalog = copy.deepcopy(self.catalog)
        path = self.home / self.backend['NOCTALIA_STATE']
        before_settings = path.read_bytes()
        windows = self.home / '.config/niri/ricing-windows.kdl'
        before_windows = windows.read_bytes()
        self.catalog['profiles'][new]['snapshot']['files']['.config/niri/ricing-windows.kdl'] = 'layout { gaps 24; }\n'
        before_catalog = copy.deepcopy(self.catalog)
        failed = False
        def runtime(*args):
            nonlocal failed
            if args == ('config-reload',) and not failed:
                failed = True
                raise RuntimeError('fallo simulado')
        self.backend['runtime'] = runtime
        with self.assertRaisesRegex(RuntimeError, 'se restauró'):
            self.backend['apply_profile'](self.catalog, new)
        self.assertEqual(path.read_bytes(), before_settings)
        self.assertEqual(windows.read_bytes(), before_windows)
        self.assertEqual(self.catalog, before_catalog)

    def test_invalid_niri_and_unknown_paths_never_mutate_live_files(self):
        new = self.backend['create_profile'](self.catalog, 'Incorrecto')
        path = self.home / '.config/niri/ricing-windows.kdl'
        before = path.read_bytes()
        self.catalog['profiles'][new]['snapshot']['files']['.config/niri/ricing-windows.kdl'] = 'layout { no-es-valido; }'
        with self.assertRaises(ValueError):
            self.backend['apply_profile'](self.catalog, new)
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse(self.calls)
        self.catalog['profiles'][new]['snapshot']['files']['.config/niri/config.kdl'] = 'bad'
        with self.assertRaises(ValueError):
            self.backend['apply_profile'](self.catalog, new)
        self.assertFalse(self.calls)

    def test_disconnected_output_is_preserved_but_never_sent_to_noctalia(self):
        layout = {'default': str(self.photo), 'monitors': {
            'eDP-1': str(self.photo), 'HDMI-A-1': '/missing/disconnected-wallpaper.png'}}
        before = copy.deepcopy(layout)
        self.backend['set_wallpapers'](layout)
        self.assertEqual(self.calls, [('wallpaper-set', str(self.photo)),
                                     ('wallpaper-set', 'eDP-1', str(self.photo))])
        self.assertEqual(layout, before)
        self.calls.clear()
        new = self.backend['create_profile'](self.catalog, 'Solo portátil')
        self.catalog['profiles'][new]['wallpapers'] = layout
        self.backend['apply_profile'](self.catalog, new)
        self.assertFalse(any('HDMI-A-1' in call for call in self.calls))
        self.assertEqual(self.catalog['profiles'][new]['wallpapers'], before)

    def test_niri_mode_zero_is_active_and_disabled_output_is_ignored(self):
        from subprocess import CompletedProcess
        response = CompletedProcess([], 0, stdout=json.dumps({
            'eDP-1': {'current_mode': 0}, 'HDMI-A-1': {'current_mode': None}}))
        with patch('subprocess.run', return_value=response):
            self.assertEqual(self.real_connected_outputs(), {'eDP-1'})

    def test_preview_reads_real_image_before_allowing_selection(self):
        ui = runpy.run_path(str(ROOT / 'home/.local/share/ricing-profiles/carousel.py'))
        view = ui['Carousel'].__new__(ui['Carousel'])
        view.backend = self.backend
        for attribute in ('preview_image', 'preview_name', 'choose_file_button', 'file_status'):
            setattr(view, attribute, Mock())
        view.preview_file(self.photo)
        self.assertEqual(view.selected_file, self.photo)
        view.choose_file_button.set_sensitive.assert_called_with(True)
        view.preview_file(self.home / 'missing.png')
        self.assertIsNone(view.selected_file)
        view.choose_file_button.set_sensitive.assert_called_with(False)


    def test_same_image_is_stored_once_and_unused_copies_are_held_reversibly(self):
        first = self.backend['import_wallpaper'](self.photo)
        self.assertEqual(self.backend['import_wallpaper'](self.photo), first)
        assets = self.backend['STATE'].parent / 'assets'
        orphan = assets / 'huerfano.png'
        Image.new('RGB', (8, 8), 'red').save(orphan)
        report = self.backend['clean_assets'](self.catalog)
        self.assertEqual(report['unused'], [orphan])
        self.assertTrue(orphan.is_file())  # Solo informa sin confirmación.
        self.backend['clean_assets'](self.catalog, apply=True)
        self.assertFalse(orphan.exists())
        self.assertTrue((self.backend['STATE'].parent / 'trash/assets/huerfano.png').is_file())
        self.assertTrue(Path(first).is_file())  # Lo que usa un tema nunca se mueve.

    def test_switching_back_and_forth_does_not_multiply_wallpaper_copies(self):
        new = self.backend['create_profile'](self.catalog, 'Alternativo')
        self.catalog['profiles'][new]['snapshot']['noctalia']['dock']['icon_size'] = 48
        assets = self.backend['STATE'].parent / 'assets'
        for target in (new, 'liquid-clear', new, 'liquid-clear'):
            self.backend['apply_profile'](self.catalog, target)
        self.assertEqual(len(list(assets.glob('*'))), 1)

    def test_reapplying_active_theme_is_a_no_op(self):
        before = (self.home / self.backend['NOCTALIA_STATE']).read_bytes()
        self.assertFalse(self.backend['apply_profile'](self.catalog, self.catalog['active']))
        self.assertEqual(self.calls, [])
        self.assertEqual((self.home / self.backend['NOCTALIA_STATE']).read_bytes(), before)

    def test_interrupted_apply_can_be_restored(self):
        new = self.backend['create_profile'](self.catalog, 'Alternativo')
        windows = self.home / '.config/niri/ricing-windows.kdl'
        settings = self.home / self.backend['NOCTALIA_STATE']
        before_windows, before_settings = windows.read_bytes(), settings.read_bytes()
        self.catalog['profiles'][new]['snapshot']['files']['.config/niri/ricing-windows.kdl'] = 'layout { gaps 24; }\n'
        class Killed(BaseException):
            pass  # Simula la muerte del proceso: el rollback normal no llega a ejecutarse.
        def runtime(*args):
            if args == ('config-reload',):
                raise Killed()
        self.backend['runtime'] = runtime
        with self.assertRaises(Killed):
            self.backend['apply_profile'](self.catalog, new)
        self.assertNotEqual(windows.read_bytes(), before_windows)
        catalog = self.backend['load_catalog']()
        self.assertIsNotNone(self.backend['pending_transaction']())
        self.backend['runtime'] = lambda *args: self.calls.append(args)
        self.backend['restore_transaction'](catalog)
        self.assertEqual(windows.read_bytes(), before_windows)
        self.assertEqual(settings.read_bytes(), before_settings)
        self.assertIsNone(self.backend['pending_transaction']())
        self.assertIn(('config-reload',), self.calls)

    def test_successful_apply_leaves_no_pending_transaction(self):
        new = self.backend['create_profile'](self.catalog, 'Alternativo')
        self.catalog['profiles'][new]['snapshot']['noctalia']['dock']['icon_size'] = 48
        self.backend['apply_profile'](self.catalog, new)
        self.assertIsNone(self.backend['pending_transaction']())

    def test_automatic_bar_color_follows_palette_and_mode_is_saved(self):
        pid = self.backend['create_profile'](self.catalog, 'Barra')
        bar = self.catalog['profiles'][pid]['snapshot']['noctalia']['bar']['principal']
        bar['color'] = '#112233'
        bar['icon_color'] = 'primary'
        palette = self.backend['profile_colors'](self.catalog['profiles'][pid])
        self.backend['save_profile_colors'](self.catalog, pid, palette,
                                            {'color': '', 'icon_color': '', 'border': '#ABCDEF'}, 'light')
        saved = self.catalog['profiles'][pid]['snapshot']['noctalia']
        self.assertNotIn('color', saved['bar']['principal'])  # Fijo → automático.
        self.assertEqual(saved['bar']['principal']['icon_color'], 'primary')  # Rol nativo intacto.
        self.assertEqual(saved['bar']['principal']['border'], '#ABCDEF')
        self.assertEqual(saved['theme']['mode'], 'light')
        self.assertEqual(self.backend['profile_mode'](self.catalog['profiles'][pid]), 'light')

    def test_duplicate_gets_unique_name_and_names_cannot_repeat(self):
        copy_id = self.backend['duplicate_profile'](self.catalog, self.catalog['active'])
        original = self.catalog['profiles'][self.catalog['active']]['name']
        self.assertEqual(self.catalog['profiles'][copy_id]['name'], original + ' (copia)')
        again = self.backend['duplicate_profile'](self.catalog, self.catalog['active'])
        self.assertEqual(self.catalog['profiles'][again]['name'], original + ' (copia) 2')
        with self.assertRaisesRegex(ValueError, 'Ya existe'):
            self.backend['valid_name'](original.upper(), self.catalog)
        self.assertEqual(self.backend['valid_name'](original, self.catalog, self.catalog['active']), original)

    def test_noctalia_overwriting_settings_after_reload_is_corrected(self):
        self.backend['SETTLE_DELAY'] = 0
        new = self.backend['create_profile'](self.catalog, 'Alternativo')
        self.catalog['profiles'][new]['snapshot']['noctalia']['dock']['icon_size'] = 48
        path = self.home / self.backend['NOCTALIA_STATE']
        stale = path.read_text()
        overwritten = []
        def runtime(*args):
            self.calls.append(args)
            if args[0] == 'wallpaper-set' and not overwritten:
                overwritten.append(True)
                path.write_text(stale)  # Noctalia guarda su estado antiguo en memoria.
        self.backend['runtime'] = runtime
        self.backend['apply_profile'](self.catalog, new)
        self.assertEqual(self.backend['read_settings']()['dock']['icon_size'], 48)
        self.assertGreaterEqual(self.calls.count(('config-reload',)), 2)
        self.assertEqual(self.catalog['active'], new)

    def test_persistent_overwrite_rolls_back_instead_of_reporting_success(self):
        self.backend['SETTLE_DELAY'] = 0
        new = self.backend['create_profile'](self.catalog, 'Alternativo')
        self.catalog['profiles'][new]['snapshot']['noctalia']['dock']['icon_size'] = 48
        path = self.home / self.backend['NOCTALIA_STATE']
        stale = path.read_text()
        def runtime(*args):
            if args[0] == 'config-reload':
                path.write_text(stale)
        self.backend['runtime'] = runtime
        with self.assertRaisesRegex(RuntimeError, 'se restauró'):
            self.backend['apply_profile'](self.catalog, new)
        self.assertNotEqual(self.catalog['active'], new)
    def test_manual_palette_file_includes_terminal_section_noctalia_requires(self):
        pid = self.backend['create_profile'](self.catalog, 'Terminal')
        palette = self.backend['profile_colors'](self.catalog['profiles'][pid])
        self.backend['save_profile_colors'](self.catalog, pid, palette, {})
        data = json.loads(self.catalog['profiles'][pid]['snapshot']['files'][self.backend['MANUAL_PALETTE']])
        for mode in ('dark', 'light'):
            terminal = data[mode]['terminal']
            self.assertEqual(set(terminal['normal']), {'black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white'})
            self.assertEqual(terminal['background'], data[mode]['mSurface'])
            self.assertIn('selectionBg', terminal)
        self.assertEqual(self.backend['checked_palette'](data), self.catalog['profiles'][pid]['snapshot']['palette'])
    def test_behavior_settings_are_per_theme_and_other_theme_keeps_its_own(self):
        base = self.catalog['active']
        new = self.backend['create_profile'](self.catalog, 'Mac')
        snap = self.catalog['profiles'][new]['snapshot']['noctalia']
        snap.setdefault('notification', {})['position'] = 'bottom_right'
        snap.setdefault('osd', {})['position'] = 'top_right'
        snap['dock']['auto_hide'] = False
        self.backend['apply_profile'](self.catalog, new)
        live = self.backend['read_settings']()
        self.assertEqual((live['notification']['position'], live['osd']['position'], live['dock']['auto_hide']),
                         ('bottom_right', 'top_right', False))
        self.backend['apply_profile'](self.catalog, base)
        live = self.backend['read_settings']()
        self.assertNotEqual(live.get('notification', {}).get('position'), 'bottom_right')
        self.assertNotEqual(live.get('osd', {}).get('position'), 'top_right')
        self.assertTrue(live['dock']['auto_hide'])

    def test_scope_migration_fills_new_sections_with_current_shared_values(self):
        catalog = json.loads(self.backend['STATE'].read_text())
        for profile in catalog['profiles'].values():
            profile['snapshot']['noctalia'].pop('notification', None)
        catalog['scope_version'] = 2
        self.backend['save_catalog'](catalog)
        settings = self.backend['read_settings']()
        settings['notification'] = {'position': 'top_left'}
        self.backend['atomic_write'](self.home / self.backend['NOCTALIA_STATE'], self.backend['dump_settings'](settings))
        migrated = self.backend['load_catalog']()
        self.assertEqual(migrated['scope_version'], self.backend['SCOPE_VERSION'])
        for profile in migrated['profiles'].values():
            self.assertEqual(profile['snapshot']['noctalia']['notification']['position'], 'top_left')
    def test_nested_launcher_size_is_per_theme_and_keeps_shared_pins(self):
        base = self.catalog['active']
        settings = self.backend['read_settings']()
        settings['shell']['launcher'] = {'width': 760, 'pinned': ['app-comun']}
        self.backend['atomic_write'](self.home / self.backend['NOCTALIA_STATE'], self.backend['dump_settings'](settings))
        self.catalog = self.backend['load_catalog']()
        self.catalog['profiles'][base]['snapshot'] = self.backend['capture_style']()
        new = self.backend['create_profile'](self.catalog, 'Spotlight')
        self.catalog['profiles'][new]['snapshot']['noctalia']['shell.launcher'].update(width=900, search_position='top')
        self.backend['apply_profile'](self.catalog, new)
        launcher = self.backend['read_settings']()['shell']['launcher']
        self.assertEqual((launcher['width'], launcher['search_position'], launcher['pinned']), (900, 'top', ['app-comun']))
        self.backend['apply_profile'](self.catalog, base)
        launcher = self.backend['read_settings']()['shell']['launcher']
        self.assertEqual(launcher['width'], 760)
        self.assertNotIn('search_position', launcher)
        self.assertEqual(launcher['pinned'], ['app-comun'])
    def test_desktop_widgets_layout_is_per_theme(self):
        base = self.catalog['active']
        settings = self.backend['read_settings']()
        settings['desktop_widgets'] = {'enabled': True, 'widget_order': ['w1'],
                                       'widget': {'w1': {'type': 'sysmon', 'cx': 88.0, 'cy': 800.0}}}
        self.backend['atomic_write'](self.home / self.backend['NOCTALIA_STATE'], self.backend['dump_settings'](settings))
        self.catalog['profiles'][base]['snapshot'] = self.backend['capture_style']()
        new = self.backend['create_profile'](self.catalog, 'Escritorio')
        self.catalog['profiles'][new]['snapshot']['noctalia']['desktop_widgets']['widget']['w1']['cy'] = 120.0
        self.backend['apply_profile'](self.catalog, new)
        self.assertEqual(self.backend['read_settings']()['desktop_widgets']['widget']['w1']['cy'], 120.0)
        self.backend['apply_profile'](self.catalog, base)
        self.assertEqual(self.backend['read_settings']()['desktop_widgets']['widget']['w1']['cy'], 800.0)
    def test_animation_preset_and_dock_pins_are_per_theme(self):
        anim = self.home / '.config/niri/nirimation.kdl'
        anim.write_text('// animacion: slide-right\nanimations {\n}\n')
        config = self.home / '.config/niri/config.kdl'
        config.write_text(config.read_text() + 'include "nirimation.kdl"\n')
        catalog = self.backend['load_catalog']()  # Recoge el archivo nuevo en los temas existentes.
        base = catalog['active']
        self.assertIn('.config/niri/nirimation.kdl', catalog['profiles'][base]['snapshot']['files'])
        new = self.backend['create_profile'](catalog, 'Mac')
        snap = catalog['profiles'][new]['snapshot']
        snap['files']['.config/niri/nirimation.kdl'] = '// animacion: macos\nanimations {\n}\n'
        snap['noctalia']['dock']['pinned'] = ['org.gnome.Nautilus']
        self.backend['apply_profile'](catalog, new)
        self.assertIn('macos', anim.read_text())
        self.assertEqual(self.backend['read_settings']()['dock']['pinned'], ['org.gnome.Nautilus'])
        self.backend['apply_profile'](catalog, base)
        self.assertIn('slide-right', anim.read_text())
        self.assertNotEqual(self.backend['read_settings']()['dock'].get('pinned'), ['org.gnome.Nautilus'])
    def test_lockscreen_look_is_per_theme_but_security_is_shared(self):
        base = self.catalog['active']
        settings = self.backend['read_settings']()
        settings['lockscreen'] = {'fingerprint': True, 'tint_intensity': 0.2}
        settings['lockscreen_widgets'] = {'enabled': True, 'widget': {'t': {'type': 'clock', 'cy': 432.0}}}
        self.backend['atomic_write'](self.home / self.backend['NOCTALIA_STATE'], self.backend['dump_settings'](settings))
        self.catalog['profiles'][base]['snapshot'] = self.backend['capture_style']()
        new = self.backend['create_profile'](self.catalog, 'Bloqueo')
        n = self.catalog['profiles'][new]['snapshot']['noctalia']
        n['lockscreen']['tint_intensity'] = 0.05
        n['lockscreen_widgets']['widget']['t']['cy'] = 200.0
        self.backend['apply_profile'](self.catalog, new)
        live = self.backend['read_settings']()
        self.assertEqual((live['lockscreen']['tint_intensity'], live['lockscreen_widgets']['widget']['t']['cy']), (0.05, 200.0))
        self.backend['apply_profile'](self.catalog, base)
        live = self.backend['read_settings']()
        self.assertEqual((live['lockscreen']['tint_intensity'], live['lockscreen_widgets']['widget']['t']['cy']), (0.2, 432.0))
        self.assertTrue(live['lockscreen']['fingerprint'])
    def test_optional_files_absent_in_one_theme_are_removed_when_applying_it(self):
        base = self.catalog['active']
        fastfetch = self.home / '.config/niri-session/fastfetch/config.jsonc'
        self.assertIsNone(self.catalog['profiles'][base]['snapshot']['files'][self.backend['OPTIONAL_STYLE_FILES'][0]])
        new = self.backend['create_profile'](self.catalog, 'Gota')
        self.catalog['profiles'][new]['snapshot']['files']['.config/niri-session/fastfetch/config.jsonc'] = '{"logo": "gota"}\n'
        self.backend['apply_profile'](self.catalog, new)
        self.assertEqual(fastfetch.read_text(), '{"logo": "gota"}\n')
        self.backend['apply_profile'](self.catalog, base)
        self.assertFalse(fastfetch.exists())
    def test_wallpaper_hook_is_per_theme(self):
        base = self.catalog['active']
        new = self.backend['create_profile'](self.catalog, 'Adaptable')
        self.catalog['profiles'][new]['snapshot']['noctalia']['hooks'] = {'wallpaper_changed': ['adaptar']}
        self.backend['apply_profile'](self.catalog, new)
        self.assertEqual(self.backend['read_settings']()['hooks']['wallpaper_changed'], ['adaptar'])
        self.backend['apply_profile'](self.catalog, base)
        self.assertNotIn('wallpaper_changed', self.backend['read_settings']().get('hooks', {}))

    def test_foreign_live_state_never_overwrites_outgoing_theme(self):
        # Incidente 2026-11-12: Liquid Glass activo en el catálogo pero Noctalia con la
        # configuración de Base (sin su gancho); al salir se guardaba Base como Liquid Glass.
        base = self.catalog['active']
        glass = self.backend['create_profile'](self.catalog, 'Cristal')
        self.catalog['profiles'][glass]['snapshot']['noctalia']['hooks'] = {'wallpaper_changed': ['adaptar']}
        self.catalog['profiles'][glass]['snapshot']['noctalia']['dock']['position'] = 'bottom'
        self.backend['apply_profile'](self.catalog, glass)
        saved = copy.deepcopy(self.catalog['profiles'][glass]['snapshot'])
        settings_path = self.home / self.backend['NOCTALIA_STATE']
        live = self.backend['read_settings']()
        live['hooks']['wallpaper_changed'] = []
        live['dock']['position'] = 'left'
        self.backend['atomic_write'](settings_path, self.backend['dump_settings'](live))
        self.backend['notify'] = lambda message: None
        self.backend['apply_profile'](self.catalog, base)
        self.assertEqual(self.catalog['profiles'][glass]['snapshot'], saved)
        history = list((self.backend['STATE'].parent / 'history' / glass).glob('*.json'))
        self.assertEqual(len(history), 1)
        self.assertEqual(json.loads(history[0].read_text())['snapshot']['noctalia']['dock']['position'], 'left')
        self.backend['apply_profile'](self.catalog, glass)
        self.assertEqual(self.backend['read_settings']()['dock']['position'], 'bottom')

    def test_outgoing_theme_keeps_previous_version_in_history(self):
        base = self.catalog['active']
        new = self.backend['create_profile'](self.catalog, 'Alternativo')
        self.backend['apply_profile'](self.catalog, new)
        live = self.backend['read_settings']()
        live['dock']['icon_size'] = 40  # Ajuste legítimo hecho en Noctalia.
        self.backend['atomic_write'](self.home / self.backend['NOCTALIA_STATE'], self.backend['dump_settings'](live))
        self.backend['apply_profile'](self.catalog, base)
        self.assertEqual(self.catalog['profiles'][new]['snapshot']['noctalia']['dock']['icon_size'], 40)
        history = list((self.backend['STATE'].parent / 'history' / new).glob('*.json'))
        self.assertEqual(len(history), 1)
        self.assertEqual(json.loads(history[0].read_text())['snapshot']['noctalia']['dock']['icon_size'], 32)

    def test_apply_holds_lock_shared_with_wallpaper_hook(self):
        import fcntl
        new = self.backend['create_profile'](self.catalog, 'Alternativo')
        lock_path = self.backend['STATE'].parent / 'apply.lock'
        seen = []
        def runtime(*args):
            with lock_path.open('a') as other:
                try:
                    fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    seen.append('libre')
                except BlockingIOError:
                    seen.append('ocupado')
        self.backend['runtime'] = runtime
        self.backend['apply_profile'](self.catalog, new)
        self.assertEqual(set(seen[1:]), {'ocupado'})  # seen[0] = status, previo a mutar.
        with lock_path.open('a') as other:
            fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)  # Liberado al terminar.

    def test_rollback_is_settled_too(self):
        new = self.backend['create_profile'](self.catalog, 'Alternativo')
        self.catalog['profiles'][new]['snapshot']['noctalia']['dock']['icon_size'] = 48
        settings = self.home / self.backend['NOCTALIA_STATE']
        before = self.backend['scoped_view'](tomllib.loads(settings.read_text()))
        def failing_settle(expected_text, attempts=3):
            if 'icon_size = 48' in expected_text:
                raise RuntimeError('Noctalia restauró su configuración anterior')
        self.backend['settle_settings'] = failing_settle
        with self.assertRaises(RuntimeError):
            self.backend['apply_profile'](self.catalog, new)
        self.assertEqual(self.backend['scoped_view'](tomllib.loads(settings.read_text())), before)

    def test_settle_removes_keys_the_theme_does_not_define(self):
        # 2026-12-14: Noctalia reescribía claves del tema anterior que el nuevo no tiene
        # (shell.style, dock.background_color) y el reintento no las quitaba: no se podía cambiar.
        settings = self.home / self.backend['NOCTALIA_STATE']
        wanted = self.backend['read_settings']()
        wanted.setdefault('dock', {}).pop('background_color', None)
        wanted.setdefault('shell', {}).pop('style', None)
        expected = self.backend['dump_settings'](wanted)
        stale = copy.deepcopy(wanted)
        stale['dock']['background_color'] = 'surface'
        stale['shell']['style'] = {'glass_rim': 0.01}
        stale['ajeno'] = {'valor': 1}  # Cambio fuera del tema: se conserva.
        self.backend['atomic_write'](settings, self.backend['dump_settings'](stale))
        result = tomllib.loads(self.backend['merged_settings_text_keeping_runtime'](expected))
        self.assertEqual(self.backend['scoped_view'](result), self.backend['scoped_view'](wanted))
        self.assertEqual(result['ajeno'], {'valor': 1})


class InlineColorPickerTests(unittest.TestCase):
    def setUp(self):
        self.ui = runpy.run_path(str(ROOT / 'home/.local/share/ricing-profiles/carousel.py'))
        cls = self.ui['Carousel']
        self.view = cls.__new__(cls)
        self.view.pages = Mock()
        self.view.picker_page = None
        self.view.colors_status = Mock()
        self.entry = Mock()
        self.entry.get_text.return_value = '#112233'
        self.gtk = Mock()
        self.buttons = {}
        def button(**options):
            widget = Mock()
            self.buttons[options['label']] = widget
            return widget
        self.gtk.Button.side_effect = button
        color = self.ui['Gdk'].RGBA()
        color.parse('#AABBCC')
        self.gtk.ColorChooserWidget.return_value.get_rgba.return_value = color
        self.globals = cls.open_color_picker.__globals__
        self.original_gtk = self.globals['Gtk']
        self.globals['Gtk'] = self.gtk

    def tearDown(self):
        self.globals['Gtk'] = self.original_gtk

    def test_color_choice_stays_in_existing_stack_and_updates_only_on_accept(self):
        self.view.open_color_picker('Fondo', self.entry)
        self.view.pages.add_named.assert_called_once_with(self.view.picker_page, 'color-picker')
        self.view.pages.set_visible_child_name.assert_called_with('color-picker')
        self.gtk.ColorChooserWidget.return_value.set_property.assert_called_with('show-editor', True)
        self.entry.set_text.assert_not_called()
        self.buttons['Usar este color'].connect.call_args.args[1]()
        self.entry.set_text.assert_called_once_with('#AABBCC')
        self.view.pages.set_visible_child_name.assert_called_with('colors')

    def test_cancel_and_escape_preserve_color_draft_and_return_to_colors(self):
        self.view.open_color_picker('Fondo', self.entry)
        self.buttons['Cancelar'].connect.call_args.args[1]()
        self.entry.set_text.assert_not_called()
        self.view.pages.set_visible_child_name.assert_called_with('colors')
        self.view.busy = False
        self.view.file_page = None
        self.view.pages.get_visible_child_name.return_value = 'color-picker'
        self.assertTrue(self.view.key_pressed(None, self.ui['Gdk'].KEY_Escape, None, None))
        self.view.pages.set_visible_child_name.assert_called_with('colors')
        self.entry.set_text.assert_not_called()


class LiveReloadTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.home = Path(self.temporary.name)
        self.module = runpy.run_path(str(ROOT / 'home/.local/share/ricing-profiles/carousel.py'))
        self.backend = {'HOME_DIR': self.home,
                        'STATE': self.home / '.local/state/ricing-profiles/catalog.json'}
        for name in ('.local/share/ricing-profiles/carousel.py', '.local/bin/ricing-profiles',
                     '.local/state/ricing-profiles/catalog.json',
                     '.config/niri-session/fuzzel/ricing-palette.ini'):
            path = self.home / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('initial')
        self.application = Mock()
        self.application.carousel = Mock(busy=False, editing=None, file_page=None)
        self.controller = self.module['LiveReload'](self.application, self.backend)
        self.controller.reload = Mock()

    def tearDown(self):
        self.controller.close()
        self.temporary.cleanup()

    def pump(self, until, timeout=1.5):
        import time
        context = self.module['GLib'].MainContext.default()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            while context.pending():
                context.iteration(False)
            if until():
                return
            time.sleep(0.01)
        self.fail('No llegó la notificación de recarga')

    def test_atomic_source_replacement_triggers_one_reload_without_polling(self):
        target = self.controller.ui_path
        temporary = target.with_suffix('.tmp')
        temporary.write_text('updated')
        temporary.replace(target)
        self.pump(lambda: self.controller.reload.called)
        self.controller.reload.assert_called_once()
        self.assertFalse(self.controller.pending)
        self.assertEqual(self.controller.source, 0)

    def test_editing_defers_reload_and_preserves_the_draft(self):
        self.application.carousel.editing = 'profile-id'
        target = self.controller.ui_path
        file = self.module['Gio'].File.new_for_path(str(target))
        self.controller.changed(None, file, None, None)
        self.pump(lambda: self.controller.source == 0)
        self.controller.reload.assert_not_called()
        self.assertTrue(self.controller.pending)
        self.assertEqual(self.application.carousel.editing, 'profile-id')
        self.application.carousel.editing = None
        self.controller.when_idle()
        self.pump(lambda: self.controller.reload.called)
        self.controller.reload.assert_called_once()


if __name__ == '__main__':
    unittest.main()
