// Alle Bibliotheken und Programme, die PiScreenPortal nutzt (Hilfe-Tab).
// Bei neuen Abhaengigkeiten auch THIRD_PARTY_LICENSES.md ergaenzen; die Tests
// vergleichen beide Listen mit requirements.txt.
// use: Schluessel fuer die Beschreibung in i18n.js ("lib.<use>").
window.PISP_LICENSES = [
  {group: "python", items: [
    {name: "Python", use: "python", license: "PSF-2.0", url: "https://www.python.org/", licenseUrl: "https://docs.python.org/3/license.html"},
    {name: "Flask", use: "flask", license: "BSD-3-Clause", url: "https://flask.palletsprojects.com/", licenseUrl: "https://github.com/pallets/flask/blob/main/LICENSE.txt"},
    {name: "Werkzeug", use: "werkzeug", license: "BSD-3-Clause", url: "https://werkzeug.palletsprojects.com/", licenseUrl: "https://github.com/pallets/werkzeug/blob/main/LICENSE.txt"},
    {name: "Jinja2", use: "jinja", license: "BSD-3-Clause", url: "https://jinja.palletsprojects.com/", licenseUrl: "https://github.com/pallets/jinja/blob/main/LICENSE.txt"},
    {name: "MarkupSafe", use: "markupsafe", license: "BSD-3-Clause", url: "https://markupsafe.palletsprojects.com/", licenseUrl: "https://github.com/pallets/markupsafe/blob/main/LICENSE.txt"},
    {name: "ItsDangerous", use: "itsdangerous", license: "BSD-3-Clause", url: "https://itsdangerous.palletsprojects.com/", licenseUrl: "https://github.com/pallets/itsdangerous/blob/main/LICENSE.txt"},
    {name: "Click", use: "click", license: "BSD-3-Clause", url: "https://click.palletsprojects.com/", licenseUrl: "https://github.com/pallets/click/blob/main/LICENSE.txt"},
    {name: "Blinker", use: "blinker", license: "MIT", url: "https://blinker.readthedocs.io/", licenseUrl: "https://github.com/pallets-eco/blinker/blob/main/LICENSE.txt"},
    {name: "qrcode", use: "qrcode", license: "BSD-3-Clause", url: "https://github.com/lincolnloop/python-qrcode", licenseUrl: "https://github.com/lincolnloop/python-qrcode/blob/main/LICENSE"},
    {name: "Pillow", use: "pillow", license: "MIT-CMU", url: "https://python-pillow.org/", licenseUrl: "https://github.com/python-pillow/Pillow/blob/main/LICENSE"},
  ]},
  {group: "system", items: [
    {name: "Chromium", use: "chromium", license: "BSD-3-Clause", more: true, url: "https://www.chromium.org/Home/", licenseUrl: "https://chromium.googlesource.com/chromium/src/+/main/LICENSE"},
    {name: "UxPlay", use: "uxplay", license: "GPL-3.0", url: "https://github.com/FDH2/UxPlay", licenseUrl: "https://github.com/FDH2/UxPlay/blob/master/LICENSE"},
    {name: "GStreamer", use: "gstreamer", license: "LGPL-2.1+", more: true, url: "https://gstreamer.freedesktop.org/", licenseUrl: "https://spdx.org/licenses/LGPL-2.1-or-later.html"},
    {name: "Avahi", use: "avahi", license: "LGPL-2.1+", url: "https://avahi.org/", licenseUrl: "https://spdx.org/licenses/LGPL-2.1-or-later.html"},
    {name: "xrandr, xset, xsetroot", use: "xorg", license: "MIT (X11)", url: "https://www.x.org/", licenseUrl: "https://gitlab.freedesktop.org/xorg/app/xrandr/-/blob/master/COPYING"},
    {name: "wlr-randr", use: "wlrrandr", license: "MIT", url: "https://sr.ht/~emersion/wlr-randr/", licenseUrl: "https://spdx.org/licenses/MIT.html"},
    {name: "wlopm", use: "wlopm", license: "GPL-3.0", url: "https://git.sr.ht/~leon_plickat/wlopm", licenseUrl: "https://spdx.org/licenses/GPL-3.0-or-later.html"},
    {name: "xdotool", use: "xdotool", license: "BSD-3-Clause", url: "https://github.com/jordansissel/xdotool", licenseUrl: "https://github.com/jordansissel/xdotool/blob/master/COPYRIGHT"},
    {name: "wmctrl", use: "wmctrl", license: "GPL-2.0+", url: "https://github.com/Conservatory/wmctrl", licenseUrl: "https://spdx.org/licenses/GPL-2.0-or-later.html"},
    {name: "unclutter", use: "unclutter", license: "Public Domain", url: "https://packages.debian.org/stable/unclutter", licenseUrl: "https://packages.debian.org/stable/unclutter"},
    {name: "unclutter-xfixes", use: "unclutter", license: "MIT", url: "https://github.com/Airblader/unclutter-xfixes", licenseUrl: "https://github.com/Airblader/unclutter-xfixes/blob/master/LICENSE"},
    {name: "NetworkManager (nmcli)", use: "nmcli", license: "GPL-2.0+ / LGPL-2.1+", url: "https://networkmanager.dev/", licenseUrl: "https://gitlab.freedesktop.org/NetworkManager/NetworkManager/-/blob/main/COPYING"},
    {name: "iw", use: "iw", license: "ISC", url: "https://wireless.docs.kernel.org/en/latest/en/users/documentation/iw.html", licenseUrl: "https://spdx.org/licenses/ISC.html"},
    {name: "systemd", use: "systemd", license: "LGPL-2.1+", more: true, url: "https://systemd.io/", licenseUrl: "https://github.com/systemd/systemd/blob/main/LICENSE.LGPL2.1"},
    {name: "procps-ng (pgrep, pkill)", use: "procps", license: "GPL-2.0+ / LGPL-2.1+", url: "https://gitlab.com/procps-ng/procps", licenseUrl: "https://gitlab.com/procps-ng/procps/-/blob/master/COPYING"},
    {name: "sudo", use: "sudo", license: "ISC", more: true, url: "https://www.sudo.ws/", licenseUrl: "https://www.sudo.ws/about/license/"},
    {name: "Git", use: "git", license: "GPL-2.0", url: "https://git-scm.com/", licenseUrl: "https://github.com/git/git/blob/master/COPYING"},
    {name: "DejaVu Fonts", use: "dejavu", license: "Bitstream Vera", more: true, url: "https://dejavu-fonts.github.io/", licenseUrl: "https://dejavu-fonts.github.io/License.html"},
  ]},
  {group: "web", items: [
    {name: "Feather Icons", use: "icons", license: "MIT", url: "https://feathericons.com/", licenseUrl: "https://github.com/feathericons/feather/blob/main/LICENSE"},
    {name: "Lucide Icons", use: "icons", license: "ISC", url: "https://lucide.dev/", licenseUrl: "https://lucide.dev/license"},
  ]},
];
