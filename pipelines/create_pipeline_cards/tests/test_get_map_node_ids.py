import json
import os
import sys
from pathlib import Path
from unittest import mock

import pytest

# The OpenHEXA SDK builds its client at import time and needs these to be set.
os.environ.setdefault("HEXA_SERVER_URL", "http://localhost")
os.environ.setdefault("HEXA_TOKEN", "test")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pipeline  # noqa: E402


def _call():
    return pipeline.get_map_node_ids("snt-development")


def test_missing_webapp_is_logged_as_a_run_message_and_raised():
    run = mock.Mock()
    response = {"content": None, "errors": ["WEBAPP_NOT_FOUND"]}
    with mock.patch.object(pipeline, "current_run", run), mock.patch.object(
        pipeline, "_gql", return_value={"readWebappFile": response}
    ):
        with pytest.raises(ValueError, match="WEBAPP_NOT_FOUND") as exc:
            _call()

    run.log_error.assert_called_once()
    logged = run.log_error.call_args.args[0]
    assert logged == str(exc.value)
    assert "snt-pipelines-orchestrator-cockpit" in logged
    assert "must be deployed" in logged


def test_empty_file_is_logged_as_a_run_message_and_raised():
    run = mock.Mock()
    with mock.patch.object(pipeline, "current_run", run), mock.patch.object(
        pipeline, "_gql", return_value={"readWebappFile": None}
    ):
        with pytest.raises(ValueError, match="Failed to read"):
            _call()

    run.log_error.assert_called_once()
    assert "must be deployed" not in run.log_error.call_args.args[0]


def test_map_without_nodes_is_logged_as_a_run_message_and_raised():
    run = mock.Mock()
    response = {"content": json.dumps({"nodes": []}), "errors": None}
    with mock.patch.object(pipeline, "current_run", run), mock.patch.object(
        pipeline, "_gql", return_value={"readWebappFile": response}
    ):
        with pytest.raises(ValueError, match="declares no nodes"):
            _call()

    run.log_error.assert_called_once()


def test_valid_map_returns_node_ids_without_error_message():
    run = mock.Mock()
    response = {"content": json.dumps({"nodes": [{"id": "a"}, {"id": "b"}]}), "errors": None}
    with mock.patch.object(pipeline, "current_run", run), mock.patch.object(
        pipeline, "_gql", return_value={"readWebappFile": response}
    ):
        assert _call() == {"a", "b"}

    run.log_error.assert_not_called()
