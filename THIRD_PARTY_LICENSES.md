# Third-party licenses

PiScreenPortal itself is released under the [MIT License](LICENSE).

It uses the projects below. The Python packages and programs are not part of
this repository; `install.sh` downloads them from PyPI and the package
sources of the operating system. Only a few icons are included directly, their
license texts are at the end of this file.

The same list is shown in the web interface under *Help*
(`static/licenses.js`). Entries marked with \* contain further parts under other
licenses.

## Python packages (installed by pip into the virtual environment)

| Project | Used for | License |
|---|---|---|
| [Python](https://www.python.org/) | Runs the PiScreenPortal service | [PSF-2.0](https://docs.python.org/3/license.html) |
| [Flask](https://flask.palletsprojects.com/) | Web server and API | [BSD-3-Clause](https://github.com/pallets/flask/blob/main/LICENSE.txt) |
| [Werkzeug](https://werkzeug.palletsprojects.com/) | HTTP handling (part of Flask) | [BSD-3-Clause](https://github.com/pallets/werkzeug/blob/main/LICENSE.txt) |
| [Jinja2](https://jinja.palletsprojects.com/) | HTML templates (part of Flask) | [BSD-3-Clause](https://github.com/pallets/jinja/blob/main/LICENSE.txt) |
| [MarkupSafe](https://markupsafe.palletsprojects.com/) | Safe HTML output (part of Flask) | [BSD-3-Clause](https://github.com/pallets/markupsafe/blob/main/LICENSE.txt) |
| [ItsDangerous](https://itsdangerous.palletsprojects.com/) | Signed login cookies (part of Flask) | [BSD-3-Clause](https://github.com/pallets/itsdangerous/blob/main/LICENSE.txt) |
| [Click](https://click.palletsprojects.com/) | Command line (part of Flask) | [BSD-3-Clause](https://github.com/pallets/click/blob/main/LICENSE.txt) |
| [Blinker](https://blinker.readthedocs.io/) | Internal events (part of Flask) | [MIT](https://github.com/pallets-eco/blinker/blob/main/LICENSE.txt) |
| [qrcode](https://github.com/lincolnloop/python-qrcode) | QR code with the web address | [BSD-3-Clause](https://github.com/lincolnloop/python-qrcode/blob/main/LICENSE) |
| [Pillow](https://python-pillow.org/) | Image output for the QR code | [MIT-CMU](https://github.com/python-pillow/Pillow/blob/main/LICENSE) |

## Programs on the Raspberry Pi (installed by apt or part of the OS)

| Project | Used for | License |
|---|---|---|
| [Chromium](https://www.chromium.org/Home/) | Shows the web pages | [BSD-3-Clause](https://chromium.googlesource.com/chromium/src/+/main/LICENSE) \* |
| [UxPlay](https://github.com/FDH2/UxPlay) | AirPlay receiver | [GPL-3.0](https://github.com/FDH2/UxPlay/blob/master/LICENSE) |
| [GStreamer](https://gstreamer.freedesktop.org/) | Video and audio for AirPlay | [LGPL-2.1+](https://spdx.org/licenses/LGPL-2.1-or-later.html) \* |
| [Avahi](https://avahi.org/) | Makes the Pi visible for AirPlay | [LGPL-2.1+](https://spdx.org/licenses/LGPL-2.1-or-later.html) |
| [xrandr, xset, xsetroot](https://www.x.org/) | Monitor detection, layout and standby on X11 | [MIT (X11)](https://gitlab.freedesktop.org/xorg/app/xrandr/-/blob/master/COPYING) |
| [wlr-randr](https://sr.ht/~emersion/wlr-randr/) | Rotation and resolution on Wayland | [MIT](https://spdx.org/licenses/MIT.html) |
| [wlopm](https://git.sr.ht/~leon_plickat/wlopm) | Monitor standby on Wayland | [GPL-3.0](https://spdx.org/licenses/GPL-3.0-or-later.html) |
| [xdotool](https://github.com/jordansissel/xdotool) | Reloads pages and finds windows | [BSD-3-Clause](https://github.com/jordansissel/xdotool/blob/master/COPYRIGHT) |
| [wmctrl](https://github.com/Conservatory/wmctrl) | Places windows on the right monitor | [GPL-2.0+](https://spdx.org/licenses/GPL-2.0-or-later.html) |
| [unclutter](https://packages.debian.org/stable/unclutter) | Hides the mouse pointer | [Public Domain](https://packages.debian.org/stable/unclutter) |
| [unclutter-xfixes](https://github.com/Airblader/unclutter-xfixes) | Hides the mouse pointer | [MIT](https://github.com/Airblader/unclutter-xfixes/blob/master/LICENSE) |
| [NetworkManager (nmcli)](https://networkmanager.dev/) | Wi-Fi management | [GPL-2.0+ / LGPL-2.1+](https://gitlab.freedesktop.org/NetworkManager/NetworkManager/-/blob/main/COPYING) |
| [iw](https://wireless.docs.kernel.org/en/latest/en/users/documentation/iw.html) | Wi-Fi power saving status | [ISC](https://spdx.org/licenses/ISC.html) |
| [systemd](https://systemd.io/) | Autostart service | [LGPL-2.1+](https://github.com/systemd/systemd/blob/main/LICENSE.LGPL2.1) \* |
| [procps-ng (pgrep, pkill)](https://gitlab.com/procps-ng/procps) | Finds and stops kiosk processes | [GPL-2.0+ / LGPL-2.1+](https://gitlab.com/procps-ng/procps/-/blob/master/COPYING) |
| [sudo](https://www.sudo.ws/) | Restart, shutdown and updates | [ISC](https://www.sudo.ws/about/license/) \* |
| [Git](https://git-scm.com/) | App updates | [GPL-2.0](https://github.com/git/git/blob/master/COPYING) |
| [DejaVu Fonts](https://dejavu-fonts.github.io/) | Fonts on the displays | [Bitstream Vera](https://dejavu-fonts.github.io/License.html) \* |

## Included in the web interface

| Project | Used for | License |
|---|---|---|
| [Feather Icons](https://feathericons.com/) | Icons in this interface | [MIT](https://github.com/feathericons/feather/blob/main/LICENSE) |
| [Lucide Icons](https://lucide.dev/) | Icons in this interface | [ISC](https://lucide.dev/license) |

## License text: Feather Icons

```text
The MIT License (MIT)

Copyright (c) 2013-2023 Cole Bemis

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## License text: Lucide Icons

```text
ISC License

Copyright (c) 2026 Lucide Icons and Contributors

Permission to use, copy, modify, and/or distribute this software for any
purpose with or without fee is hereby granted, provided that the above
copyright notice and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
```
