from processors.readme_cleaner import build_readme_excerpt, clean_readme


def test_clean_readme_removes_badges_code_and_html_noise() -> None:
    raw_readme = """
    # Demo Project
    ![badge](https://img.shields.io/badge/test-green)
    <img src="logo.png" />
    A self-hosted trading workflow demo.

    ```bash
    pip install demo
    ```

    [Documentation](https://example.com/docs)
    """

    cleaned = clean_readme(raw_readme, max_chars=500)

    assert "shields.io" not in cleaned
    assert "pip install demo" not in cleaned
    assert "Documentation" in cleaned
    assert "self-hosted trading workflow demo" in cleaned


def test_build_readme_excerpt_truncates_long_text() -> None:
    cleaned = "A" * 200
    excerpt = build_readme_excerpt(cleaned, limit=50)

    assert len(excerpt) == 50
    assert excerpt.endswith("...")
