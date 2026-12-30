from app.services.date_extraction import find_date_expressions


def test_weekday_with_next_and_time():
    text = "Préparer le rapport technique pour lundi prochain à 14h."
    assert find_date_expressions(text) == ["lundi prochain à 14h"]


def test_tomorrow_with_time():
    text = "Appelle le client demain à 10h."
    assert find_date_expressions(text) == ["demain à 10h"]


def test_two_dates_keep_message_order():
    text = "Envoie le CV vendredi. Prépare la démo dans 3 jours."
    assert find_date_expressions(text) == ["vendredi", "dans 3 jours"]


def test_no_date():
    text = "Merci de relire le document."
    assert find_date_expressions(text) == []


def test_past_date_is_ignored():
    text = "J'ai envoyé le fichier lundi dernier."
    assert find_date_expressions(text) == []


def test_number_stuck_to_unit():
    assert find_date_expressions("dans 3jours") == ["dans 3jours"]
