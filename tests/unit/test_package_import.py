from bitcoin_village import __version__


def test_package_import_exposes_phase_zero_version() -> None:
    assert __version__ == "0.0.0"
