from app.services.date_extraction import find_due_expression


def test_each_task_gets_its_own_date():
    text = "Envoie le CV vendredi. Prépare la démo dans 3 jours."
    assert find_due_expression("Envoyer le CV", text) == "vendredi"
    assert find_due_expression("Préparer la démo", text) == "dans 3 jours"


def test_task_without_date():
    text = "Envoie le CV vendredi. Relis le contrat."
    assert find_due_expression("Relire le contrat", text) is None


def test_two_dates_in_same_sentence_is_ambiguous():
    text = "Envoie le CV vendredi et prépare la démo lundi."
    assert find_due_expression("Envoyer le CV", text) is None


def test_date_describing_an_event_is_not_a_deadline():
    text = "Suite à la réunion de lundi, envoie le compte rendu."
    assert find_due_expression("Envoyer le compte rendu", text) is None


def test_unrelated_description():
    text = "Envoie le CV vendredi."
    assert find_due_expression("Réserver une salle", text) is None


def test_merged_tasks_get_no_date():
    text = "Envoie le CV vendredi. Prépare la démo dans 3 jours."
    assert find_due_expression(text, text) is None
