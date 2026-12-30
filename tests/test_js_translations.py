# SPDX-FileCopyrightText: 2026 Rohit Girish Belagali.
# SPDX-License-Identifier: MIT

"""Test cases for the distribution of JavaScript translations."""

import json
from types import SimpleNamespace
from unittest.mock import patch

import polib
from click.testing import CliRunner

from invenio_i18n.cli import i18n
from invenio_i18n.translation_utilities.convert import po_to_i18next_json
from invenio_i18n.utils import (
    distribute_js_translations_from_directory,
    merge_js_translations,
)


def _distribute(app, tmp_path, unified_translations):
    """Distribute German translations and return the file written for the package."""
    input_directory = tmp_path / "js-translations"
    input_directory.mkdir()
    (input_directory / "de.json").write_text(json.dumps(unified_translations))

    assets = tmp_path / "assets"
    entry_point = SimpleNamespace(
        name="invenio_app_rdm", load=lambda: SimpleNamespace(path=str(assets))
    )
    with (
        app.app_context(),
        patch("invenio_i18n.utils.entry_points", return_value=[entry_point]),
    ):
        distribute_js_translations_from_directory(input_directory)

    target = assets / "translations/invenio_app_rdm/messages/de/translations.json"
    return json.loads(target.read_text())


def test_distribute_collected_and_overridden_translations(app, tmp_path):
    """Packages get plain keys, and instance translations replace their own."""
    po_file = polib.POFile()
    po_file.append(polib.POEntry(msgid="Cancel", msgstr="Abbrechen"))
    po_file.append(polib.POEntry(msgid="Save", msgstr="Speichern"))
    po_file.append(
        polib.POEntry(
            msgid="{{count}} version",
            msgid_plural="{{count}} versions",
            msgstr_plural={0: "{{count}} Version", 1: "{{count}} Versionen"},
        )
    )
    translations = {
        "invenio_app_rdm": po_to_i18next_json(po_file, "invenio-app-rdm"),
    }
    merge_js_translations(translations, {"invenio_app_rdm": {"Save": "Sichern"}})

    assert _distribute(app, tmp_path, translations) == {
        "Cancel": "Abbrechen",
        "Save": "Sichern",
        "{{count}} version": "{{count}} Version",
        "{{count}} version_plural": "{{count}} Versionen",
    }


def test_distribute_keeps_other_colons(app, tmp_path):
    """Only the prefix of the package itself is removed."""
    translations = {
        "Error: not found": "Fehler: nicht gefunden",
        "invenio_app_rdm:Status: open": "Status: offen",
    }

    assert _distribute(app, tmp_path, {"invenio_app_rdm": translations}) == {
        "Error: not found": "Fehler: nicht gefunden",
        "Status: open": "Status: offen",
    }


def test_update_writes_plain_keys(app, tmp_path):
    """The update command writes the file with plain keys, too."""
    messages = "assets/semantic-ui/translations/invenio_app_rdm/messages/de"
    po_path = tmp_path / messages / "messages.po"
    po_path.parent.mkdir(parents=True)
    po_file = polib.POFile()
    po_file.append(polib.POEntry(msgid="Save", msgstr="Speichern"))
    po_file.save(str(po_path))

    command = ["js-translation", "update", "-p", "invenio-app-rdm", "-l", "de"]
    with (
        app.app_context(),
        patch("invenio_i18n.cli.find_package_path", return_value=tmp_path),
    ):
        result = CliRunner().invoke(
            i18n, [*command, "--msgid", "Save", "--msgstr", "Sichern"]
        )

    assert result.exit_code == 0
    translations = json.loads((po_path.parent / "translations.json").read_text())
    assert translations == {"Save": "Sichern"}
