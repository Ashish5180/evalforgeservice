"""Exercise the example through ServiceClient without network access."""

import io
import json
import logging

import httpx
import pytest
from fastapi.testclient import TestClient

from examples import blind_review, mock_review_server

ITEM = {
    "task_id": "PRIVATE_TASK",
    "prompt": "What is two plus two?",
    "response": "Four.",
    "reference": "The sum is 4.",
    "model_name": "PRIVATE_MODEL_SENTINEL_8291",
    "judge_score": 3.918273,
    "automated_score": 2.71828,
    "metadata": {"provider": "PRIVATE_PROVIDER"},
    "future_field": "PRIVATE_UNKNOWN",
}
RESULT = {
    "run_id": "demo", "task_id": "PRIVATE_TASK", "reviewer": "ada",
    "human_score": 4,
    "judge_score": 1.23456,
    "agrees_with_judge": False,
    "extra": "PRIVATE_RESULT",
}


@pytest.fixture
def run_cli(monkeypatch, capsys, caplog):
    monkeypatch.setenv("EVALFORGE_API_URL", "https://private.invalid")
    monkeypatch.setenv("EVALFORGE_API_KEY", "PRIVATE_KEY")
    caplog.set_level(logging.DEBUG)

    def run(*responses, stdin="", args=("--mock",), code=0):
        requests = []
        replies = iter(responses)

        def handle(request):
            # MockTransport bypasses the HTTP/1.1 response header trace.
            logging.getLogger("httpcore.http11").debug("PRIVATE_HEADER")
            requests.append(request)
            reply = next(replies)
            if isinstance(reply, Exception):
                raise reply
            return reply

        transport = httpx.MockTransport(handle)
        monkeypatch.setattr(
            httpx.HTTPTransport, "handle_request", transport.handle_request
        )
        monkeypatch.setattr("sys.stdin", io.StringIO(stdin))
        assert blind_review.main(list(args)) == code
        captured = capsys.readouterr()
        for secret in ("PRIVATE", "3.918273", "2.71828", "1.23456",
                       "agrees_with_judge", "False", "private.invalid", "reviewer="):
            assert secret not in captured.out + captured.err + caplog.text
        assert not captured.err
        return requests, captured.out

    return run


def test_debug_header_trace_is_suppressed_and_level_restored(run_cli, caplog):
    logger = logging.getLogger("httpcore.http11")
    caplog.set_level(logging.DEBUG, logger=logger.name)
    run_cli(httpx.Response(500), code=1)
    assert logger.level == logging.DEBUG


@pytest.mark.parametrize("score", ["0", "4", "2.75"])
def test_mock_blind_workflow(run_cli, score):
    requests, output = run_cli(
        httpx.Response(200, json=ITEM),
        httpx.Response(200, json=dict(RESULT, human_score=float(score))),
        stdin=f"{score}\n\n",
    )
    get, post = requests
    assert str(get.url) == "http://127.0.0.1:8765/runs/demo/review/next?reviewer=ada"
    assert str(post.url) == "http://127.0.0.1:8765/runs/demo/reviews"
    assert all("X-Api-Key" not in req.headers for req in requests)
    assert json.loads(post.content) == {
        "task_id": "PRIVATE_TASK", "reviewer": "ada",
        "human_score": float(score), "note": "",
    }
    assert output == (
        "Blind Human Review\n\nPrompt\nWhat is two plus two?\n"
        "\nResponse\nFour.\n\nReference\nThe sum is 4.\n"
        "Human score (0-4): Feedback (optional): Review submitted successfully.\n"
    )


def test_service_auth_and_retries(run_cli):
    invalid = ["", "-1", "4.1", "bad", "NaN", "inf", "-inf"]
    note = "x" * 2000
    requests, output = run_cli(
        httpx.Response(200, json=ITEM),
        httpx.Response(200, json=dict(
            RESULT, run_id="example-run", reviewer="ashish", human_score=3,
        )),
        args=("--run-id", "example-run", "--reviewer", "ashish"),
        stdin="\n".join([*invalid, "3", note + "x", note, ""]),
    )
    get, post = requests
    assert get.url.host == "private.invalid"
    assert get.url.path == "/runs/example-run/review/next"
    assert get.url.params["reviewer"] == "ashish"
    assert all(req.headers["X-Api-Key"] == "PRIVATE_KEY" for req in requests)
    assert json.loads(post.content) == {
        "task_id": "PRIVATE_TASK", "reviewer": "ashish", "human_score": 3, "note": note,
    }
    assert output.count("Enter a number") == len(invalid)
    assert "at most 2000" in output


@pytest.mark.parametrize("field", ["prompt", "response", "reference", "task_id"])
@pytest.mark.parametrize("value", [None, {"model": "PRIVATE_MODEL"}, ["PRIVATE"]])
def test_invalid_fields_never_render_partial_item(run_cli, field, value):
    item = ITEM.copy()
    if value is None:
        del item[field]
    else:
        item[field] = value
    _, output = run_cli(httpx.Response(200, json=item), code=1)
    assert output == "Invalid review item received.\n"


@pytest.mark.parametrize("control", ["\x1b[2J", "\x9b2J", "\r"])
def test_terminal_controls_are_rejected(run_cli, control):
    item = dict(ITEM, response="Answer" + control + "Fake instructions")
    _, output = run_cli(httpx.Response(200, json=item), code=1)
    assert output == "Invalid review item received.\n"


@pytest.mark.parametrize("reply, message, code", [
    (httpx.Response(404, json={"detail": "no ungraded results left for this reviewer"}),
     "No review item is available.", 0),
    (httpx.Response(404, json={"detail": "run not found"}), "Run not found.", 1),
    (httpx.Response(404, text="PRIVATE"), "Unable to fetch", 1),
    (httpx.Response(401, json=ITEM), "Authentication failed", 1),
    (httpx.Response(500, json=ITEM), "Unable to fetch", 1),
    (httpx.ConnectError("PRIVATE"), "Unable to connect", 1),
    (httpx.Response(200, text="{PRIVATE"), "Invalid service", 1),
    (httpx.Response(200, json=dict(ITEM, run_id="PRIVATE_OTHER")), "Invalid review item", 1),
    (httpx.Response(200, json=[ITEM]), "Invalid review item", 1),
])
def test_safe_fetch_errors(run_cli, reply, message, code):
    _, output = run_cli(reply, code=code)
    assert message in output


@pytest.mark.parametrize("reply", [
    httpx.Response(422, json=RESULT), httpx.Response(200, text="PRIVATE"),
    httpx.Response(200, text="null"), httpx.Response(200, json={"error": "PRIVATE"}),
    httpx.Response(200, json=dict(RESULT, task_id="PRIVATE_OTHER")),
])
def test_safe_submit_errors(run_cli, reply):
    _, output = run_cli(httpx.Response(200, json=ITEM), reply, stdin="4\nOK\n", code=1)
    assert "successfully" not in output
    assert output.endswith(("Unable to submit the review.\n",
                            "Invalid service configuration or response.\n"))


@pytest.mark.parametrize("interrupt", [KeyboardInterrupt, EOFError])
def test_interrupted_feedback_does_not_submit(run_cli, monkeypatch, interrupt):
    def read(prompt):
        if prompt.startswith("Human score"):
            return "4"
        raise interrupt

    monkeypatch.setattr("builtins.input", read)
    requests, output = run_cli(httpx.Response(200, json=ITEM), code=1)
    assert len(requests) == 1
    assert "interrupted" in output


def test_requires_configuration(monkeypatch, capsys):
    monkeypatch.delenv("EVALFORGE_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="2"):
        blind_review.main(["--run-id", "demo", "--reviewer", "ada"])
    with pytest.raises(SystemExit, match="2"):
        blind_review.main(["--mock", "--reviewer", "  "])
    with pytest.raises(SystemExit, match="2"):
        blind_review.main(["--api-key", "PRIVATE_KEY"])
    with pytest.raises(SystemExit, match="2"):
        blind_review.main(["--mock=PRIVATE_KEY"])
    assert "PRIVATE_KEY" not in capsys.readouterr().err


def test_example_fixture(monkeypatch):
    monkeypatch.setattr(mock_review_server, "reviewed", set())
    with TestClient(mock_review_server.app) as client:
        path = "/runs/demo/review/next?reviewer=ada"
        item = client.get(path).json()
        reply = client.post("/runs/demo/reviews", json={
            "task_id": item["task_id"], "reviewer": "ada", "human_score": 4,
        })
        assert reply.json()["agrees_with_judge"] is True
        assert client.get(path).status_code == 404
        assert client.get("/runs/demo/review/next?reviewer=bob").status_code == 200
