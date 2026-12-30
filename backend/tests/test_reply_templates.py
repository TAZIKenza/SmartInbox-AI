from app.services.reply_templates import build_reply


def test_accept_professional():
    assert build_reply("accept", "professional") == (
        "Bonjour,\n\nC'est noté, je m'en occupe.\n\nCordialement."
    )


def test_each_intention_is_different():
    texts = {build_reply(i, "professional") for i in ("accept", "decline", "clarify")}
    assert len(texts) == 3


def test_unknown_tone_is_professional():
    assert build_reply("accept", "x") == build_reply("accept", "professional")
