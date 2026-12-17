from shared.release import daemon_identifier


def test_the_app_prefix_of_a_daemon_goes_under_the_bundle_id():
    assert daemon_identifier("vladas.banda", "banda", "banda-daemon") == "vladas.banda.daemon"


def test_a_daemon_without_the_app_prefix_keeps_its_whole_name():
    assert daemon_identifier("vladas.banda", "banda", "helper") == "vladas.banda.helper"
