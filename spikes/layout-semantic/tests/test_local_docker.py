import pytest

from spike2.container_runtime import require_local_endpoint


@pytest.mark.parametrize(
    "endpoint",
    ["tcp://localhost:2375", "ssh://server", "https://remote", "npipe://remote/pipe/docker"],
)
def test_network_docker_daemons_refused(endpoint):
    with pytest.raises(ValueError, match="local"):
        require_local_endpoint(endpoint)


@pytest.mark.parametrize(
    "endpoint", ["unix:///var/run/docker.sock", "npipe:////./pipe/dockerDesktopLinuxEngine"]
)
def test_local_socket_endpoints_allowed(endpoint):
    assert require_local_endpoint(endpoint) == endpoint
