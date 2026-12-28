from gi.repository import GObject, Xviewer


class RicingCristal(GObject.Object, Xviewer.WindowActivatable):
    window = GObject.property(type=Xviewer.Window)

    def do_activate(self):
        self.window.get_style_context().add_class("xviewer-window")

    def do_deactivate(self):
        self.window.get_style_context().remove_class("xviewer-window")
