
import argparse
import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path


OUTPUT_FILE = Path(
    "simulation/synthetic_messages_v12_personal.json"
)

LANGUAGES = ("fr", "en", "ar")
CATEGORY = "personal"
SOURCE = "synthetic_v12_personal"


# Chaque famille représente une conversation personnelle.
# Les trois textes expriment le même contexte dans trois langues.
SCENARIOS = [
    (
        "friend_weekend_invitation",
        "Salut ! Ça te dit qu'on se retrouve samedi après-midi pour prendre un café et discuter un peu ? Ça fait longtemps qu'on ne s'est pas vus.",
        "Hey! Would you like to meet on Saturday afternoon for coffee and a chat? It has been a long time since we last saw each other.",
        "مرحباً! ما رأيك أن نلتقي يوم السبت بعد الظهر لشرب القهوة والدردشة قليلاً؟ لقد مر وقت طويل منذ آخر لقاء بيننا."
    ),
    (
        "family_check_in",
        "Coucou, je voulais prendre de tes nouvelles. Comment s'est passée ta semaine ? J'espère que tout va bien de ton côté.",
        "Hi, I just wanted to check how you are doing. How was your week? I hope everything is going well on your side.",
        "مرحباً، أردت الاطمئنان عليك. كيف مر أسبوعك؟ أتمنى أن تكون أمورك بخير."
    ),
    (
        "birthday_party_invitation",
        "Coucou ! J'organise mon anniversaire dimanche prochain à la maison vers 17 h. Ça me ferait vraiment plaisir que tu viennes fêter ça avec nous !",
        "Hey! I am celebrating my birthday at home next Sunday around 5 p.m. I would really love you to come and celebrate with us!",
        "مرحباً! سأحتفل بعيد ميلادي يوم الأحد المقبل في المنزل حوالي الساعة الخامسة مساءً. سأكون سعيدة جداً بحضورك للاحتفال معنا!"
    ),
    (
        "family_lunch_plan",
        "Bonjour à tous ! Est-ce qu'on pourrait déjeuner ensemble chez mes parents ce dimanche ? Cela nous ferait plaisir de passer un moment en famille.",
        "Hello everyone! Could we have lunch together at my parents' house this Sunday? It would be lovely to spend some time as a family.",
        "مرحباً بالجميع! ما رأيكم أن نتناول الغداء معاً في منزل والديّ يوم الأحد؟ سيكون من الجميل أن نقضي بعض الوقت مع العائلة."
    ),
    (
        "friend_apology",
        "Je voulais m'excuser pour ma réaction d'hier. J'étais stressé et je n'aurais pas dû te parler comme ça. J'espère qu'on pourra en discuter tranquillement.",
        "I wanted to apologize for how I reacted yesterday. I was stressed and should not have spoken to you that way. I hope we can talk about it calmly.",
        "أردت أن أعتذر عن ردة فعلي أمس. كنت متوتراً ولم يكن من المفترض أن أتحدث معك بتلك الطريقة. أتمنى أن نتحدث عن الأمر بهدوء."
    ),
    (
        "friend_thank_you",
        "Merci beaucoup pour ton aide hier ! Tu m'as vraiment facilité les choses et j'apprécie énormément que tu aies pris le temps de m'aider.",
        "Thank you so much for your help yesterday! You really made things easier for me, and I truly appreciate you taking the time to help.",
        "شكراً جزيلاً على مساعدتك أمس! لقد سهلت عليّ الأمور كثيراً، وأقدر حقاً أنك خصصت وقتاً لمساعدتي."
    ),
    (
        "vacation_discussion",
        "On réfléchit à partir quelques jours à la plage pendant les vacances d'été. Tu connais un endroit sympa et tranquille où on pourrait séjourner ?",
        "We are thinking about spending a few days at the beach during the summer holidays. Do you know a nice and quiet place where we could stay?",
        "نفكر في قضاء بضعة أيام على الشاطئ خلال العطلة الصيفية. هل تعرف مكاناً جميلاً وهادئاً يمكننا الإقامة فيه؟"
    ),
    (
        "family_visit",
        "Bonjour ma tante ! Je pensais passer vous voir vendredi après-midi si vous êtes disponibles. Cela fait longtemps que je ne suis pas venue.",
        "Hello Auntie! I was thinking of visiting you on Friday afternoon if you are available. It has been a long time since my last visit.",
        "مرحباً خالتي! فكرت في زيارتكم يوم الجمعة بعد الظهر إذا كنتم متفرغين. لقد مر وقت طويل منذ آخر زيارة لي."
    ),
    (
        "friend_movie_night",
        "Tu es libre ce soir ? On pourrait regarder un film ensemble à la maison et commander quelque chose à manger.",
        "Are you free tonight? We could watch a movie together at home and order something to eat.",
        "هل أنت متفرغ هذا المساء؟ يمكننا مشاهدة فيلم معاً في المنزل وطلب بعض الطعام."
    ),
    (
        "personal_support",
        "Je sais que tu traverses une période difficile en ce moment. Si tu as besoin de parler ou simplement de compagnie, je suis là pour toi.",
        "I know you are going through a difficult time right now. If you need to talk or simply have some company, I am here for you.",
        "أعلم أنك تمر بفترة صعبة حالياً. إذا احتجت إلى الحديث أو إلى بعض الرفقة فقط، فأنا هنا من أجلك."
    ),
    (
        "family_good_news",
        "J'ai une bonne nouvelle à vous annoncer ! J'ai enfin obtenu mon permis de conduire après plusieurs semaines de préparation. Je suis tellement contente !",
        "I have some good news to share! I finally passed my driving test after several weeks of preparation. I am so happy!",
        "لدي خبر سار أود إخباركم به! حصلت أخيراً على رخصة السياقة بعد عدة أسابيع من الاستعداد. أنا سعيدة جداً!"
    ),
    (
        "friend_plan_change",
        "Désolé, je vais avoir un peu de retard pour notre rendez-vous. Le bus est bloqué dans les embouteillages. Je t'envoie un message dès que j'arrive.",
        "Sorry, I am going to be a little late for our meeting. The bus is stuck in traffic. I will message you as soon as I arrive.",
        "آسف، سأتأخر قليلاً عن موعدنا. الحافلة عالقة في الازدحام. سأرسل لك رسالة بمجرد وصولي."
    ),
    (
        "sibling_shared_memory",
        "Je suis retombé sur nos anciennes photos de vacances quand on était petits. Ça m'a rappelé tellement de bons souvenirs !",
        "I came across our old holiday photos from when we were children. They brought back so many lovely memories!",
        "عثرت على صور عطلتنا القديمة عندما كنا صغاراً. لقد أعادت إليّ الكثير من الذكريات الجميلة!"
    ),
    (
        "friend_advice_request",
        "J'hésite entre deux appartements et j'aimerais bien avoir ton avis. Est-ce que tu pourrais passer les voir avec moi ce week-end ?",
        "I am choosing between two apartments and would really like your opinion. Could you come and see them with me this weekend?",
        "أنا متردد بين شقتين وأود معرفة رأيك. هل يمكنك مرافقتي لمعاينتهما خلال عطلة نهاية الأسبوع؟"
    ),
    (
        "colleague_private_gathering",
        "Salut ! Quelques anciens collègues se retrouvent vendredi soir pour dîner ensemble, en dehors du travail. Ça te dirait de nous rejoindre ?",
        "Hey! A few former colleagues are getting together for dinner on Friday evening, outside of work. Would you like to join us?",
        "مرحباً! سيلتقي بعض الزملاء السابقين لتناول العشاء مساء الجمعة خارج إطار العمل. هل ترغب في الانضمام إلينا؟"
    ),
    (
        "family_wedding_news",
        "Nous sommes très heureux de vous annoncer que le mariage de votre cousin aura lieu le 12 juillet. Nous espérons vous voir tous réunis pour cette belle occasion.",
        "We are very happy to announce that your cousin's wedding will take place on July 12. We hope to see everyone together for this special occasion.",
        "يسعدنا إخباركم بأن حفل زفاف ابن عمكم سيقام يوم 12 يوليو. نتمنى أن نراكم جميعاً مجتمعين في هذه المناسبة الجميلة."
    ),
    (
        "friend_shared_hobby",
        "J'ai découvert un nouveau club de randonnée près de chez nous. Les sorties ont lieu le dimanche matin. Tu voudrais essayer avec moi la semaine prochaine ?",
        "I discovered a new hiking club near our neighborhood. They organize trips on Sunday mornings. Would you like to try it with me next week?",
        "اكتشفت نادياً جديداً للمشي الجبلي بالقرب من منطقتنا. تنظم رحلات يوم الأحد صباحاً. هل ترغب في تجربته معي الأسبوع المقبل؟"
    ),
    (
        "family_health_wishes",
        "J'espère que tu te sens mieux aujourd'hui. Repose-toi bien et prends soin de toi. Donne-moi de tes nouvelles quand tu en auras envie.",
        "I hope you are feeling better today. Get some rest and take care of yourself. Let me know how you are doing whenever you feel like it.",
        "أتمنى أن تكون حالتك أفضل اليوم. خذ قسطاً من الراحة واعتن بنفسك. أخبرني عن أحوالك عندما ترغب في ذلك."
    ),
    (
        "friend_congratulations",
        "Félicitations pour ton nouveau travail ! Je suis vraiment content pour toi. Tu as fait beaucoup d'efforts pour arriver jusque-là.",
        "Congratulations on your new job! I am really happy for you. You worked very hard to get to this point.",
        "ألف مبروك على عملك الجديد! أنا سعيد جداً من أجلك. لقد بذلت جهداً كبيراً للوصول إلى هذه المرحلة."
    ),
    (
        "family_recipe_exchange",
        "Tu pourrais m'envoyer la recette du gâteau que tu as préparé dimanche ? Tout le monde l'a adoré et j'aimerais essayer de le refaire.",
        "Could you send me the recipe for the cake you made on Sunday? Everyone loved it, and I would like to try making it myself.",
        "هل يمكنك إرسال وصفة الكعكة التي حضرتها يوم الأحد؟ لقد أعجبت الجميع وأود تجربة إعدادها بنفسي."
    ),
    (
        "friend_music_recommendation",
        "J'ai écouté l'album dont tu m'as parlé hier et j'ai beaucoup aimé ! Tu as d'autres artistes du même style à me conseiller ?",
        "I listened to the album you told me about yesterday, and I really liked it! Do you have any other artists in the same style to recommend?",
        "استمعت إلى الألبوم الذي حدثتني عنه أمس وأعجبني كثيراً! هل لديك فنانون آخرون من نفس النوع يمكنك اقتراحهم عليّ؟"
    ),
    (
        "family_arrival_update",
        "Je viens d'arriver à la gare. Le train était à l'heure et je vais prendre un taxi pour rentrer. À tout à l'heure !",
        "I have just arrived at the station. The train was on time, and I am going to take a taxi home. See you soon!",
        "وصلت للتو إلى المحطة. كان القطار في موعده وسأستقل سيارة أجرة للعودة إلى المنزل. أراكم قريباً!"
    ),
    (
        "friend_weekend_cancellation",
        "Je suis vraiment désolé, je ne pourrai finalement pas venir demain. Un imprévu familial m'oblige à rester à la maison. On peut reporter à la semaine prochaine ?",
        "I am really sorry, but I will not be able to come tomorrow after all. A family matter means I have to stay home. Could we reschedule for next week?",
        "أنا آسف جداً، لن أتمكن من الحضور غداً في النهاية. هناك أمر عائلي طارئ يجعلني مضطراً للبقاء في المنزل. هل يمكننا تأجيل اللقاء إلى الأسبوع المقبل؟"
    ),
    (
        "friend_new_pet",
        "Regarde la photo que je viens de t'envoyer ! Nous avons adopté un petit chat hier. Il est encore timide, mais il commence déjà à explorer toute la maison.",
        "Look at the photo I just sent you! We adopted a little cat yesterday. It is still shy, but it is already starting to explore the whole house.",
        "انظر إلى الصورة التي أرسلتها لك للتو! لقد تبنينا قطة صغيرة أمس. لا تزال خجولة، لكنها بدأت بالفعل في استكشاف المنزل كله."
    ),
    (
        "family_holiday_greeting",
        "Je vous souhaite de très belles fêtes ! Profitez bien de ces moments ensemble et transmettez mes salutations à toute la famille.",
        "Wishing you all a wonderful holiday season! Enjoy these moments together and send my greetings to the whole family.",
        "أتمنى لكم أعياداً سعيدة! استمتعوا بهذه اللحظات معاً وبلغوا تحياتي لجميع أفراد العائلة."
    ),
    (
        "friend_personal_confidence",
        "Je voulais te remercier pour notre conversation d'hier. Ça m'a fait du bien de pouvoir parler librement avec toi sans avoir peur d'être jugé.",
        "I wanted to thank you for our conversation yesterday. It felt good to speak openly with you without worrying about being judged.",
        "أردت أن أشكرك على حديثنا أمس. شعرت بالراحة لأنني تمكنت من التحدث معك بصراحة دون الخوف من أن تحكم عليّ."
    ),
    (
        "family_shopping_plan",
        "Je vais faire quelques achats samedi matin. Si tu veux, on peut y aller ensemble et déjeuner ensuite dans notre restaurant habituel.",
        "I am going shopping on Saturday morning. If you want, we can go together and have lunch afterward at our usual restaurant.",
        "سأذهب للتسوق صباح السبت. إذا أردت، يمكننا الذهاب معاً وتناول الغداء بعد ذلك في مطعمنا المعتاد."
    ),
    (
        "friend_reunion",
        "Ça fait presque un an qu'on n'a pas organisé de soirée tous ensemble. Je propose qu'on choisisse une date et qu'on réunisse toute la bande !",
        "It has been almost a year since we organized an evening together. I suggest we choose a date and get the whole group together!",
        "لقد مرّ ما يقارب عاماً منذ أن نظمنا سهرة معاً. أقترح أن نختار موعداً ونجمع جميع الأصدقاء!"
    ),
    (
        "family_gratitude",
        "Je voulais simplement vous dire merci pour votre accueil ce week-end. J'ai passé un excellent moment avec vous et je suis heureuse de vous avoir dans ma vie.",
        "I just wanted to thank you for welcoming me this weekend. I had a wonderful time with you, and I am grateful to have you in my life.",
        "أردت فقط أن أشكركم على حسن استقبالكم لي خلال عطلة نهاية الأسبوع. قضيت وقتاً رائعاً معكم وأنا ممتنة لوجودكم في حياتي."
    ),
    (
        "friend_lost_contact",
        "Salut ! Cela fait longtemps qu'on n'a pas discuté. Je me demandais comment tu allais et ce que tu devenais ces derniers temps. Ce serait sympa de reprendre contact.",
        "Hey! It has been a long time since we last talked. I was wondering how you are doing and what you have been up to lately. It would be nice to catch up.",
        "مرحباً! لقد مر وقت طويل منذ آخر حديث بيننا. كنت أتساءل عن أحوالك وما الذي تفعله هذه الأيام. سيكون من الجميل أن نتواصل من جديد."
    ),
]


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"\s+", " ", text).strip()
    return text


def generate_rows(seed: int) -> list[dict]:
    rows = []

    for family, fr, en, ar in SCENARIOS:
        translations = {
            "fr": fr,
            "en": en,
            "ar": ar,
        }

        for language, content in translations.items():
            rows.append({
                "id": f"v12_personal_{family}_{language}",
                "content": content,
                "category": CATEGORY,
                "language": language,
                "template_family": family,
                "template_group": family,
                "urgency": None,
                "sentiment": None,
                "source": SOURCE,
            })

    random.Random(seed).shuffle(rows)
    return rows


def audit(rows: list[dict]) -> None:
    expected_families = {
        scenario[0] for scenario in SCENARIOS
    }

    ids = [row["id"] for row in rows]
    normalized_contents = [
        normalize_text(row["content"]) for row in rows
    ]

    assert len(SCENARIOS) == 30, (
        f"30 scénarios attendus, trouvé : {len(SCENARIOS)}"
    )

    assert len(expected_families) == 30, (
        "Noms de familles dupliqués."
    )

    assert len(rows) == 90, (
        f"90 messages attendus, trouvé : {len(rows)}"
    )

    assert len(ids) == len(set(ids)), (
        "Identifiants dupliqués."
    )

    assert len(normalized_contents) == len(set(normalized_contents)), (
        "Doublons de contenu détectés."
    )

    required_fields = {
        "id",
        "content",
        "category",
        "language",
        "template_family",
        "template_group",
        "urgency",
        "sentiment",
        "source",
    }

    for row in rows:
        missing = required_fields - set(row)

        assert not missing, (
            f"Champs manquants pour {row.get('id')}: {missing}"
        )

        assert isinstance(row["content"], str)
        assert row["content"].strip()
        assert row["category"] == CATEGORY
        assert row["language"] in LANGUAGES
        assert row["source"] == SOURCE
        assert row["template_family"] == row["template_group"]
        assert row["urgency"] is None
        assert row["sentiment"] is None

    language_counts = Counter(
        row["language"] for row in rows
    )

    assert language_counts == {
        "fr": 30,
        "en": 30,
        "ar": 30,
    }, f"Répartition linguistique incorrecte : {language_counts}"

    families = defaultdict(list)

    for row in rows:
        families[row["template_family"]].append(row)

    assert set(families) == expected_families, (
        "Les familles générées ne correspondent pas aux scénarios."
    )

    expected_translations = {
        family: {
            "fr": fr,
            "en": en,
            "ar": ar,
        }
        for family, fr, en, ar in SCENARIOS
    }

    for family, family_rows in families.items():
        assert len(family_rows) == 3, (
            f"{family}: 3 messages attendus."
        )

        family_languages = [
            row["language"] for row in family_rows
        ]

        assert Counter(family_languages) == Counter(LANGUAGES), (
            f"{family}: langues manquantes ou répétées."
        )

        for row in family_rows:
            language = row["language"]

            assert row["content"] == expected_translations[family][language], (
                f"{family}: traduction incorrecte pour {language}."
            )

    print("\n=== AUDIT STRUCTUREL V12 PERSONAL ===")
    print(f"Messages : {len(rows)}")
    print(f"Scénarios : {len(SCENARIOS)}")
    print(f"Langues : {dict(language_counts)}")
    print(f"Catégories : {dict(Counter(r['category'] for r in rows))}")
    print(f"Familles : {len(families)}")
    print("Doublons exacts/normalisés : 0")
    print("Identifiants uniques : OK")
    print("Champs obligatoires : OK")
    print("Traductions vérifiées : OK")
    print("3 langues par famille : OK")
    print("Urgency/sentiment : non annotés")
    print("Audit structurel : OK")


def main():
    parser = argparse.ArgumentParser(
        description="Générer le dataset V12 personal."
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42
    )

    args = parser.parse_args()

    rows = generate_rows(args.seed)
    audit(rows)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            rows,
            file,
            ensure_ascii=False,
            indent=2
        )

    print(f"\nFichier créé : {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
