import pytest


def _terminal_reporter(config):
    return config.pluginmanager.get_plugin("terminalreporter")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when != "call":
        return

    reporter = _terminal_reporter(item.config)
    if reporter is None:
        return

    nombre = report.nodeid.split("::")[-1]
    estado = "APROBADA" if report.passed else "FALLIDA"
    reporter.write_line(f"RESULTADO: {nombre} -> {estado}")


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    aprobadas = len(terminalreporter.stats.get("passed", []))
    fallidas = len(terminalreporter.stats.get("failed", []))
    omitidas = len(terminalreporter.stats.get("skipped", []))
    total = aprobadas + fallidas + omitidas

    terminalreporter.write_sep("=", "RESUMEN DE PRUEBAS")
    terminalreporter.write_line(f"TOTAL EJECUTADAS: {total}")
    terminalreporter.write_line(f"APROBADAS: {aprobadas}")
    terminalreporter.write_line(f"FALLIDAS: {fallidas}")
    terminalreporter.write_line(f"OMITIDAS: {omitidas}")
