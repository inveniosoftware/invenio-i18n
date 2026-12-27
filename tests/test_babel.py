# SPDX-FileCopyrightText: 2015-2018 CERN.
# SPDX-FileCopyrightText: 2026 CESNET z.s.p.o.
# SPDX-License-Identifier: MIT

"""Basic tests."""

from os.path import dirname, join

import pytest
from flask_babel import force_locale, get_locale

from invenio_i18n.ext import InvenioI18N


def test_init(app):
    """Test initialization."""
    path = join(dirname(__file__), "translations")
    app.config["I18N_TRANSLATIONS_PATHS"] = [path]
    i18n = InvenioI18N(app)

    # configured paths come first, followed by the ones from entry points
    directories = i18n.get_translation_directories(app)
    assert directories[0] == path
    assert len(directories) > 1
    assert app.extensions["babel"].translation_directories == directories


def test_no_translation_directories(app):
    """Test that nothing is collected without paths and entry points."""
    i18n = InvenioI18N(app, entry_point_group=None, translation_bundle_entry_point=None)
    assert i18n.get_translation_directories(app) == []


def test_add_nonexisting_path(app):
    """Test add non-existing path."""
    app.config["I18N_TRANSLATIONS_PATHS"] = ["invalidpath"]
    pytest.raises(RuntimeError, InvenioI18N, app)


def test_force_locale_no_app_ctx():
    """Test get translations when there is no application ctx."""
    # force_locale is allowed to work outside of application context,
    # but the language is not used
    with force_locale("en"):
        assert True


def test_force_locale(app):
    """Test get translations for language with existing/missing *.mo files."""
    InvenioI18N(app)
    with app.test_request_context():
        with force_locale("en"):
            assert str(get_locale()) == "en"
        with force_locale("da"):
            assert str(get_locale()) == "da"
