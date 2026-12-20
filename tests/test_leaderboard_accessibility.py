"""Accessibility of the public leaderboard home page (issue #6)."""

def _home(client) -> str:
    response = client.get("/")
    assert response.status_code == 200
    return response.text


def test_leaderboard_table_has_caption_and_scoped_headers(client):
    page = _home(client)
    assert "<caption" in page
    assert page.count('<th scope="col">') == 9
    assert "<thead>" in page and "<tbody>" in page


def test_leaderboard_has_landmarks_and_skip_link(client):
    page = _home(client)
    assert '<html lang="en">' in page
    assert "<main>" in page
    assert '<nav aria-label="Leaderboard formats and related pages">' in page
    assert '<a class="skip-link" href="#leaderboard-table">' in page
    assert 'id="leaderboard-table"' in page
    # Skip link is the first focusable element, before the table and nav links.
    assert page.index("skip-link") < page.index("<table")
    assert "<h1>evalforge service leaderboard</h1>" in page


def test_scrollable_table_region_is_keyboard_focusable(client):
    page = _home(client)
    assert 'role="region" aria-labelledby="leaderboard-caption" tabindex="0"' in page
    assert 'id="leaderboard-caption"' in page
