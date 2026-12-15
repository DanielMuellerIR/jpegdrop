"""Update-Schalter nur beim Speichern übernehmen, fehlenden Updater erklären."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import AppKit as A
import jpegdrop
from app.menu_app import SettingsWindowController


class SettingsWindowTests(unittest.TestCase):
    def test_target_size_validation_units_and_cancel(self):
        A.NSApplication.sharedApplication().setActivationPolicy_(A.NSApplicationActivationPolicyProhibited)
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(jpegdrop, "SETTINGS_DIR", Path(directory)), \
                patch.object(jpegdrop, "SETTINGS_PATH", Path(directory) / "settings.json"):
            saved={**jpegdrop.DEFAULT_SETTINGS,"target_bytes":75500,"minimum_target_edge":64}
            jpegdrop.save_settings(saved);original=jpegdrop.SETTINGS_PATH.read_bytes()
            controller=SettingsWindowController.alloc().init()
            try:
                controller._populate_from_settings()
                self.assertEqual(controller._target_size.stringValue(),"75,5")
                self.assertFalse(controller._target_minimum.isEnabled())
                controller._target_size.setStringValue_("invalid");controller.saveAndClose_(None)
                self.assertEqual(jpegdrop.SETTINGS_PATH.read_bytes(),original)
                self.assertFalse(controller._validation_error.isHidden())
                controller._target_size.setStringValue_("50")
                controller._target_resize.setState_(A.NSControlStateValueOn);controller.targetOptionsChanged_(None)
                controller._target_minimum.setStringValue_("0");controller.saveAndClose_(None)
                self.assertEqual(jpegdrop.SETTINGS_PATH.read_bytes(),original)
                controller._target_minimum.setStringValue_("64");controller.saveAndClose_(None)
                self.assertEqual(jpegdrop.load_settings(),{**saved,"target_bytes":50000,"allow_target_resize":True})
                controller._populate_from_settings();controller._target_size.setStringValue_("99")
                controller.close_(None);controller._populate_from_settings()
                self.assertEqual(controller._target_size.stringValue(),"50")
            finally:controller._window.close()

    def test_output_modes_validate_active_fields_preserve_directory_and_cancel(self):
        A.NSApplication.sharedApplication().setActivationPolicy_(A.NSApplicationActivationPolicyProhibited)
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(jpegdrop, "SETTINGS_DIR", Path(directory)), \
                patch.object(jpegdrop, "SETTINGS_PATH", Path(directory) / "settings.json"):
            saved = {**jpegdrop.DEFAULT_SETTINGS, "recursive": True, "output_mode": "directory",
                     "output_directory": str(Path(directory)/"output")}
            jpegdrop.save_settings(saved)
            original = jpegdrop.SETTINGS_PATH.read_bytes()
            controller = SettingsWindowController.alloc().init()
            try:
                controller._populate_from_settings()
                self.assertTrue(controller._output_choose.isEnabled())
                self.assertFalse(controller._output_subdir.isEnabled())
                controller._output_mode.selectItemAtIndex_(1); controller.outputModeChanged_(None)
                controller._output_subdir.setStringValue_("../outside")
                controller.saveAndClose_(None)
                self.assertEqual(jpegdrop.SETTINGS_PATH.read_bytes(), original)
                self.assertFalse(controller._validation_error.isHidden())
                controller._output_mode.selectItemAtIndex_(0); controller.outputModeChanged_(None)
                self.assertFalse(controller._output_choose.isEnabled())
                controller.saveAndClose_(None)
                self.assertEqual(jpegdrop.load_settings(), {**saved, "output_mode": "beside"})
                controller._populate_from_settings()
                controller._recursive.setState_(A.NSControlStateValueOff)
                controller.close_(None); controller._populate_from_settings()
                self.assertEqual(controller._recursive.state(), A.NSControlStateValueOn)
            finally:
                controller._window.close()

    def test_image_options_validation_cancel_and_codec_state(self):
        A.NSApplication.sharedApplication().setActivationPolicy_(A.NSApplicationActivationPolicyProhibited)
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(jpegdrop, "SETTINGS_DIR", Path(directory)), \
                patch.object(jpegdrop, "SETTINGS_PATH", Path(directory) / "settings.json"):
            saved = {**jpegdrop.DEFAULT_SETTINGS, "codec": "webp", "preset": "verlustfrei",
                     "max_edge": 1200, "preserve_alpha": True, "background": "#123456"}
            jpegdrop.save_settings(saved)
            original = jpegdrop.SETTINGS_PATH.read_bytes()
            controller = SettingsWindowController.alloc().init()
            try:
                controller._populate_from_settings()
                self.assertEqual(controller._max_edge.stringValue(), "1200")
                self.assertTrue(controller._preserve_alpha.isEnabled())
                self.assertFalse(controller._background.isEnabled())
                controller._max_edge.setStringValue_("-3")
                controller.saveAndClose_(None)
                self.assertFalse(controller._validation_error.isHidden())
                self.assertEqual(jpegdrop.SETTINGS_PATH.read_bytes(), original)
                controller._max_edge.setStringValue_("300")
                controller.close_(None)
                controller._populate_from_settings()
                self.assertEqual(controller._max_edge.stringValue(), "1200")
                controller._max_edge.setStringValue_("300")
                controller.saveAndClose_(None)
                self.assertEqual(jpegdrop.load_settings(), {**saved, "max_edge": 300})
                controller._populate_from_settings()
                controller._codec_popup.selectItemAtIndex_(controller._codec_names.index("jpeg"))
                controller.codecChanged_(None)
                self.assertFalse(controller._preserve_alpha.isEnabled())
                self.assertEqual(controller._preserve_alpha.state(), A.NSControlStateValueOff)
                self.assertTrue(controller._background.isEnabled())
                controller.saveAndClose_(None)
                self.assertFalse(jpegdrop.load_settings()["preserve_alpha"])
                self.assertEqual(jpegdrop.load_settings()["background"], "#123456")
            finally:
                controller._window.close()

    def test_update_preference_save_cancel_and_unavailable_state(self):
        A.NSApplication.sharedApplication().setActivationPolicy_(A.NSApplicationActivationPolicyProhibited)
        class Updates:
            available = True
            automatic_checks = True
            problem = "Updates benötigen die gebaute JPEGdrop-App."
            def set_automatic_checks(self, enabled):
                self.automatic_checks = enabled
        updates = Updates()
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(jpegdrop, "SETTINGS_DIR", Path(directory)), \
                patch.object(jpegdrop, "SETTINGS_PATH", Path(directory) / "settings.json"):
            controller = SettingsWindowController.alloc().init()
            controller._update_controller = updates
            try:
                controller._populate_from_settings()
                self.assertTrue(controller._automatic_checks.isEnabled())
                self.assertEqual(controller._automatic_checks.state(), A.NSControlStateValueOn)
                controller._automatic_checks.setState_(A.NSControlStateValueOff)
                controller.close_(None)
                self.assertTrue(updates.automatic_checks)
                controller._populate_from_settings()
                self.assertEqual(controller._automatic_checks.state(), A.NSControlStateValueOn)
                controller._automatic_checks.setState_(A.NSControlStateValueOff)
                controller.saveAndClose_(None)
                self.assertFalse(updates.automatic_checks)
                self.assertEqual(jpegdrop.load_settings(), dict(jpegdrop.DEFAULT_SETTINGS))
                updates.available = False
                controller._populate_from_settings()
                self.assertFalse(controller._automatic_checks.isEnabled())
                self.assertEqual(controller._update_info.stringValue(), updates.problem)
            finally:
                controller._window.close()

class ProfileWindowTests(unittest.TestCase):
    def setUp(self):
        A.NSApplication.sharedApplication().setActivationPolicy_(A.NSApplicationActivationPolicyProhibited)
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.patches = [patch.object(jpegdrop, 'SETTINGS_DIR', self.root),
                        patch.object(jpegdrop, 'SETTINGS_PATH', self.root / 'settings.json')]
        for item in self.patches:
            item.start()
        jpegdrop.save_settings(jpegdrop.DEFAULT_SETTINGS)
        self.controller = SettingsWindowController.alloc().init()
        self.controller._populate_from_settings()

    def tearDown(self):
        if self.controller._profiles_controller:
            self.controller._profiles_controller._window.close()
        self.controller._window.close()
        for item in reversed(self.patches):
            item.stop()
        self.directory.cleanup()

    def test_profile_selection_cancel_save_and_custom_indicator(self):
        controller = self.controller
        original = jpegdrop.SETTINGS_PATH.read_bytes()
        controller._profile_popup.selectItemAtIndex_(1); controller.profileChanged_(None)
        self.assertEqual(controller._max_edge.stringValue(), '1600')
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), '„Mail“')
        self.assertEqual(jpegdrop.SETTINGS_PATH.read_bytes(), original)
        controller.close_(None); controller._populate_from_settings()
        self.assertEqual(controller._max_edge.stringValue(), '0')
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), 'Benutzerdefiniert')
        controller._profile_popup.selectItemAtIndex_(3); controller.profileChanged_(None)
        controller.saveAndClose_(None); controller._populate_from_settings()
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), '„Screenshots“')
        controller._max_edge.setStringValue_('300'); controller.controlTextDidChange_(None)
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), 'Benutzerdefiniert')
        controller._max_edge.setStringValue_('0'); controller.controlTextDidChange_(None)
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), '„Screenshots“')
        self.assertEqual(controller._preserve_finder_tags.state(), A.NSControlStateValueOff)
        controller._preserve_finder_tags.performClick_(None)
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), 'Benutzerdefiniert')
        controller.close_(None); controller._populate_from_settings()
        self.assertEqual(controller._preserve_finder_tags.state(), A.NSControlStateValueOff)
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), '„Screenshots“')
        controller._preserve_finder_tags.performClick_(None)
        controller.saveAndClose_(None); controller._populate_from_settings()
        self.assertTrue(jpegdrop.load_settings()['preserve_finder_tags'])
        self.assertEqual(controller._preserve_finder_tags.state(), A.NSControlStateValueOn)

    def test_crud_uses_unsaved_form_but_never_saves_other_settings(self):
        from app.profiles import ProfileStore
        from app.profiles_window import ProfilesWindowController
        controller = self.controller
        original = jpegdrop.SETTINGS_PATH.read_bytes()
        controller._max_edge.setStringValue_('777')
        controller._automatic_checks.setState_(A.NSControlStateValueOff)
        manager = ProfilesWindowController.alloc().init(); manager.owner = controller
        controller._profiles_controller = manager
        manager._build(); manager.reload_(None)
        manager._name.setStringValue_(' Café / „--x“ '); manager.create_(None)
        created = ProfileStore().by_name('Café / „--x“')
        self.assertEqual(created.settings()['max_edge'], 777)
        self.assertEqual(jpegdrop.SETTINGS_PATH.read_bytes(), original)
        manager._name.setStringValue_('Renamed'); manager.rename_(None)
        renamed = ProfileStore().by_name('Renamed')
        self.assertEqual(renamed.id, created.id)
        controller._max_edge.setStringValue_('999')
        with patch.object(manager, '_confirm', return_value=True):
            manager.update_(None)
        self.assertEqual(ProfileStore().by_name('Renamed').settings()['max_edge'], 999)
        manager.apply_(None)
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), '„Renamed“')
        self.assertEqual(controller._automatic_checks.state(), A.NSControlStateValueOff)
        self.assertEqual(jpegdrop.SETTINGS_PATH.read_bytes(), original)
        with patch.object(manager, '_confirm', return_value=True):
            manager.delete_(None)
        self.assertEqual(controller._max_edge.stringValue(), '999')
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), 'Benutzerdefiniert')
        self.assertEqual(jpegdrop.SETTINGS_PATH.read_bytes(), original)

    def test_bad_library_and_stale_editor_preserve_library_and_form(self):
        from app.profiles import ProfileStore
        from app.profiles_window import ProfilesWindowController
        controller = self.controller
        manager = ProfilesWindowController.alloc().init(); manager.owner = controller
        controller._profiles_controller = manager; manager._build(); manager.reload_(None)
        manager._name.setStringValue_('Concurrent'); manager.create_(None)
        selected = manager._selected()
        ProfileStore().update(selected.id, name='Other writer')
        before = (self.root / 'profiles.json').read_bytes()
        manager._name.setStringValue_('Stale'); manager.rename_(None)
        self.assertFalse(manager._error.isHidden())
        self.assertEqual((self.root / 'profiles.json').read_bytes(), before)
        (self.root / 'profiles.json').write_bytes(b'{broken')
        controller._max_edge.setStringValue_('888'); controller.controlTextDidChange_(None)
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), 'Profile nicht verfügbar')
        manager.create_(None)
        self.assertEqual((self.root / 'profiles.json').read_bytes(), b'{broken')
        controller.saveAndClose_(None)
        self.assertEqual(jpegdrop.load_settings()['max_edge'], 888)

    def test_direct_menu_application_preserves_open_draft_and_snapshots_active_name(self):
        import app.menu_app as menu
        from app.profiles import ProfileStore
        app = A.NSApplication.sharedApplication()
        with patch.object(menu, 'NSApp', app):
            delegate = menu.AppDelegate.alloc().init()
            try:
                delegate._build_main_menu(); delegate._build_status_item()
                controller = self.controller
                controller._max_edge.setStringValue_('321')
                profile = ProfileStore().list()[0]
                item = A.NSMenuItem.alloc().init()
                item.setRepresentedObject_(profile.id)
                delegate.setProfile_(item)
                self.assertEqual(jpegdrop.load_settings()['profile_id'], profile.id)
                self.assertEqual(controller._max_edge.stringValue(), '321')
                self.assertIn('Mail', delegate._current_status_text())
                ProfileStore().update(profile.id, name='Renamed')
                self.assertIn('Renamed', delegate._current_status_text())
                delegate._refresh_profile_menus()
                self.assertEqual(delegate._profile_menus[0].itemAtIndex_(1).title(), '„Renamed“')
            finally:
                delegate._jobs.shutdown()
                A.NSStatusBar.systemStatusBar().removeStatusItem_(delegate._status_item)

    def test_profile_named_like_status_is_distinct_and_selectable(self):
        from app.profiles import ProfileStore
        profile = ProfileStore().create('Benutzerdefiniert', {'codec':'png','max_edge':123})
        controller = self.controller; controller._refresh_profile_selection()
        controller._profile_popup.selectItemAtIndex_(len(controller._profiles)); controller.profileChanged_(None)
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), '„Benutzerdefiniert“')
        self.assertEqual(controller._form_settings()['profile_id'], profile.id)
        controller.saveAndClose_(None); controller._populate_from_settings()
        self.assertEqual(controller._max_edge.stringValue(), '123')
        self.assertEqual(controller._profile_popup.titleOfSelectedItem(), '„Benutzerdefiniert“')
        controller._profile_popup.selectItemAtIndex_(0); controller.profileChanged_(None)
        self.assertNotIn('profile_id', controller._form_settings())


if __name__ == "__main__":
    unittest.main()
