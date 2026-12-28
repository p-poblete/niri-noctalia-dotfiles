/*
 * Copyright (C) 2011 Red Hat, Inc.
 *
 * This program is free software; you can redistribute it and/or
 * modify it under the terms of the GNU General Public License as
 * published by the Free Software Foundation; either version 2 of the
 * License, or (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful, but
 * WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
 * General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program; if not, write to the Free Software
 * Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA
 * 02110-1301 USA.
 *
 * The NemoPreview project hereby grant permission for non-gpl compatible GStreamer
 * plugins to be used and distributed together with GStreamer and NemoPreview. This
 * permission is above and beyond the permissions granted by the GPL license
 * NemoPreview is covered by.
 *
 * Authors: Cosimo Cecchi <cosimoc@redhat.com>
 *
 */

imports.gi.versions.Gtk = '3.0';
const Gtk = imports.gi.Gtk;

const Format = imports.format;
const Gettext = imports.gettext;

const GLib = imports.gi.GLib;

const Application = imports.ui.application;
const Path = imports.util.path;
const Utils = imports.ui.utils;
const Tweener = imports.ui.tweener;
const Clutter = imports.gi.Clutter;
const MainWindow = imports.ui.mainWindow;

// RICING: copia de main.js de nemo-preview que cambia el fondo negro fijo por el color de menús
// del tema (denso, como Quick Look). El desenfoque lo pone niri. A pantalla completa sigue negro.
const OPACIDAD = 0.85;
const fondoOriginal = MainWindow.MainWindow.prototype._createAlphaBackground;
MainWindow.MainWindow.prototype._createAlphaBackground = function() {
    let nuevo = !this._background;
    fondoOriginal.call(this);
    let [hay, c] = this._gtkWindow.get_style_context().lookup_color('popover_bg_color');
    if (!nuevo || !hay)
        return;
    this._background.set_color(new Clutter.Color({ red: Math.round(c.red * 255), green: Math.round(c.green * 255),
                                                   blue: Math.round(c.blue * 255), alpha: 255 }));
    this._background.set_opacity(Math.round(OPACIDAD * 255));
};

function run(argv) {
    Gettext.bindtextdomain('nemo-extensions', Path.LOCALE_DIR);
    String.prototype.format = Format.format;

    GLib.set_application_name('NemoPreview');

    let slowdownEnv = GLib.getenv('NEMO_PREVIEW_SLOWDOWN_FACTOR');
    if (slowdownEnv) {
        let factor = parseFloat(slowdownEnv);
        if (!isNaN(factor) && factor > 0.0)
            Utils.setSlowDownFactor(factor);
    }

    Tweener.init();

    let application = new Application.Application();
    return application.run(null);
}
