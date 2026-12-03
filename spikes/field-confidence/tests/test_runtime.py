import pytest

from spike3.container_runtime import require_local_endpoint, run_container
from spike3.engine import generation_request, validate_generation


@pytest.mark.parametrize(
    "endpoint", ["tcp://localhost:2375", "ssh://host", "https://docker", "unix://remote"]
)
def test_remote_docker_refused(endpoint):
    with pytest.raises(ValueError):
        require_local_endpoint(endpoint)


def test_docker_requires_immutable_image_and_bounded_deadline(tmp_path):
    with pytest.raises(ValueError):
        run_container("tag:latest", [], "", tmp_path)
    with pytest.raises(ValueError):
        run_container("sha256:" + "a" * 64, [], "", tmp_path, timeout=601)


def test_generation_has_only_inline_images_and_explicit_template():
    request = generation_request(["YWJj"], {"id": "verbatim-string"}, "Invoice ID")
    assert request["chat_template_kwargs"]["enable_thinking"] is False
    assert request["temperature"] == 0
    assert request["max_tokens"] == 4096
    assert request["messages"][0]["content"][0]["image_url"]["url"] == "data:image/png;base64,YWJj"


def test_truncated_or_malformed_generation_never_repaired():
    with pytest.raises(ValueError):
        validate_generation(
            {"choices": [{"finish_reason": "length", "message": {"content": '{"a":1}'}}]}
        )
    with pytest.raises(ValueError):
        validate_generation(
            {"choices": [{"finish_reason": "stop", "message": {"content": '{"a":1'}}]}
        )
    assert validate_generation(
        {"choices": [{"finish_reason": "stop", "message": {"content": '{"a":1}'}}]}
    ) == {"a": 1}


def test_worker_options_do_not_allow_arbitrary_paths_or_domains():
    from spike3.worker import validate_job

    assert validate_job(
        {
            "gpu": True,
            "confidence": True,
            "domain": "fictional-v1",
            "runtime_image": "sha256:" + "a" * 64,
        }
    )["gpu"]
    for job in (
        {"gpu": "true"},
        {"model_url": "https://example.org"},
        {"domain": "customer-production"},
    ):
        with pytest.raises(ValueError):
            validate_job(job)


def test_model_volume_names_are_bounded_local_names():
    from spike3.container_runtime import model_volume_mount

    assert (
        model_volume_mount("docjson-spike3-models")
        == "type=volume,src=docjson-spike3-models,dst=/models,readonly"
    )
    for name in ("a,b", "../../etc", "x:rw", ""):
        with pytest.raises(ValueError):
            model_volume_mount(name)
