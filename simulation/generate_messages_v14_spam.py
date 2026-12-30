import json
from collections import Counter, defaultdict
from pathlib import Path

SOURCE = Path("simulation/synthetic_messages_v13_spam.json")
OUTPUT = Path("simulation/synthetic_messages_v14_spam.json")

# Seules les valeurs "content" des 10 familles ci-dessous seront modifiées.
# Les identifiants, catégories, langues, familles, groupes et autres champs
# seront conservés tels quels depuis V13.

REVISIONS = {
    "fake_account_suspension": {
        "fr": "Votre compte sera suspendu aujourd'hui en raison d'une activité inhabituelle. Pour éviter sa désactivation, confirmez immédiatement vos identifiants sur la page accessible depuis ce lien.",
        "en": "Your account will be suspended today because of unusual activity. To prevent deactivation, confirm your login details immediately on the page opened through this link.",
        "ar": "سيتم تعليق حسابكم اليوم بسبب نشاط غير معتاد. لتجنب تعطيله، أكدوا بيانات تسجيل الدخول فوراً عبر الصفحة التي يفتحها هذا الرابط."
    },
    "fake_bank_reward": {
        "fr": "Votre banque vous a sélectionné pour recevoir une récompense exceptionnelle. Pour créditer le montant sur votre compte, répondez à ce message avec votre numéro de carte et votre code PIN.",
        "en": "Your bank has selected you to receive an exceptional reward. To credit the amount to your account, reply to this message with your card number and PIN.",
        "ar": "اختاركم بنككم للحصول على مكافأة استثنائية. لإضافة المبلغ إلى حسابكم، ردوا على هذه الرسالة برقم بطاقتكم والرقم السري الخاص بها."
    },
    "fake_crypto_investment": {
        "fr": "Doublez votre investissement en quelques jours grâce à notre opportunité en cryptomonnaie. Les gains sont garantis sans risque : transférez votre argent aujourd'hui pour réserver votre place.",
        "en": "Double your investment in just a few days with our cryptocurrency opportunity. Returns are guaranteed with no risk: transfer your money today to secure your place.",
        "ar": "ضاعفوا استثماراتكم خلال أيام قليلة من خلال فرصتنا في العملات الرقمية. الأرباح مضمونة دون مخاطر: حولوا أموالكم اليوم لحجز مكانكم."
    },
    "fake_delivery_fee": {
        "fr": "Votre colis sera retourné à l'expéditeur aujourd'hui si les frais de livraison ne sont pas réglés. Confirmez également vos coordonnées bancaires via le lien ci-dessous pour maintenir la livraison.",
        "en": "Your parcel will be returned to the sender today unless the delivery fee is paid. Also confirm your banking details through the link below to keep the delivery active.",
        "ar": "سيتم إرجاع طردكم إلى المرسل اليوم إذا لم تُدفع رسوم التوصيل. أكدوا أيضاً بياناتكم البنكية عبر الرابط أدناه للحفاظ على عملية التسليم."
    },
    "fake_inheritance": {
        "fr": "Une personne que vous ne connaissez pas souhaite vous léguer une importante fortune. Pour commencer le transfert, envoyez une copie de vos documents personnels et payez les frais de dossier demandés.",
        "en": "A person you do not know wishes to leave you a large fortune. To begin the transfer, send a copy of your personal documents and pay the requested processing fee.",
        "ar": "يرغب شخص لا تعرفونه في توريثكم ثروة كبيرة. لبدء عملية التحويل، أرسلوا نسخة من وثائقكم الشخصية وادفعوا رسوم معالجة الملف المطلوبة."
    },
    "fake_prize": {
        "fr": "Félicitations ! Votre adresse a été tirée au sort pour recevoir un cadeau de grande valeur. Pour réclamer votre gain, transmettez vos coordonnées personnelles et réglez les frais de traitement.",
        "en": "Congratulations! Your address was selected in a draw to receive a valuable gift. To claim your prize, provide your personal details and pay the processing fee.",
        "ar": "تهانينا! تم اختيار عنوانكم في سحب للفوز بهدية ثمينة. للمطالبة بجائزتكم، أرسلوا بياناتكم الشخصية وادفعوا رسوم المعالجة."
    },
    "fake_prize_deadline": {
        "fr": "Dernière chance : votre cadeau doit être réclamé dans les prochaines minutes. Cliquez sur le lien reçu et saisissez vos informations personnelles pour éviter l'annulation de votre récompense.",
        "en": "Last chance: your gift must be claimed within the next few minutes. Click the link you received and enter your personal information to avoid losing your reward.",
        "ar": "الفرصة الأخيرة: يجب المطالبة بهديتكم خلال الدقائق القادمة. اضغطوا على الرابط الذي توصلتم به وأدخلوا معلوماتكم الشخصية لتجنب إلغاء المكافأة."
    },
    "fake_prize_delivery": {
        "fr": "Votre cadeau gagné lors d'un tirage est prêt à être expédié. Payez immédiatement les frais de livraison via le lien indiqué et confirmez votre adresse pour recevoir le colis.",
        "en": "The gift you won in a draw is ready to be shipped. Pay the delivery fee immediately through the link provided and confirm your address to receive the parcel.",
        "ar": "أصبحت الهدية التي فزتم بها في السحب جاهزة للشحن. ادفعوا رسوم التوصيل فوراً عبر الرابط المذكور وأكدوا عنوانكم لاستلام الطرد."
    },
    "fake_technical_invoice": {
        "fr": "Votre licence logicielle expire aujourd'hui. Pour éviter la désactivation du service, effectuez le renouvellement via le lien de paiement reçu et saisissez votre clé de licence sur cette page.",
        "en": "Your software license expires today. To avoid service deactivation, renew it through the payment link you received and enter your license key on that page.",
        "ar": "ستنتهي صلاحية رخصة البرنامج الخاصة بكم اليوم. لتجنب تعطيل الخدمة، جددوا الاشتراك عبر رابط الدفع الذي توصلتم به وأدخلوا مفتاح الترخيص في تلك الصفحة."
    },
    "fake_urgent_invoice": {
        "fr": "DERNIER AVIS : un paiement est exigé dans les deux heures pour une facture que vous n'avez peut-être pas reçue. Réglez immédiatement via le lien de ce message pour éviter des poursuites.",
        "en": "FINAL NOTICE: payment is demanded within two hours for an invoice you may not have received. Pay immediately through the link in this message to avoid legal action.",
        "ar": "إنذار أخير: يُطلب منكم الدفع خلال ساعتين مقابل فاتورة ربما لم تتوصلوا بها. ادفعوا فوراً عبر الرابط الموجود في هذه الرسالة لتجنب الإجراءات القانونية."
    }
}

EXPECTED_LANGUAGES = {"fr", "en", "ar"}


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError(
            f"Fichier source introuvable : {SOURCE}\n"
            "Vérifiez que vous exécutez le script depuis la racine du projet."
        )

    with SOURCE.open("r", encoding="utf-8") as f:
        rows = json.load(f)

    if not isinstance(rows, list):
        raise ValueError("Le fichier V13 doit contenir une liste JSON.")

    families = defaultdict(list)
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Un élément du JSON n'est pas un objet.")
        for field in ("id", "content", "category", "language", "template_family"):
            if field not in row:
                raise ValueError(f"Champ obligatoire absent : {field}")
        families[row["template_family"]].append(row)

    ids_before = [row["id"] for row in rows]
    if len(ids_before) != len(set(ids_before)):
        raise ValueError("Les identifiants ne sont pas tous uniques dans V13.")

    missing_families = set(REVISIONS) - set(families)
    if missing_families:
        raise ValueError(f"Familles absentes de V13 : {sorted(missing_families)}")

    # Valider toutes les familles avant de modifier quoi que ce soit.
    for family, translations in REVISIONS.items():
        members = families[family]
        languages = [row["language"] for row in members]
        if len(members) != 3 or set(languages) != EXPECTED_LANGUAGES:
            raise ValueError(
                f"{family} doit contenir exactement un message FR, EN et AR. "
                f"Trouvé : {languages}"
            )
        if set(translations) != EXPECTED_LANGUAGES:
            raise ValueError(f"Traductions incomplètes pour {family}.")

    revised_count = 0
    for row in rows:
        family = row["template_family"]
        if family in REVISIONS:
            row["content"] = REVISIONS[family][row["language"]]
            revised_count += 1

    if len(rows) != 90:
        raise ValueError(f"Nombre inattendu de messages : {len(rows)} (90 attendus).")
    if revised_count != 30:
        raise ValueError(f"Nombre inattendu de messages révisés : {revised_count} (30 attendus).")
    if [row["id"] for row in rows] != ids_before:
        raise ValueError("Les identifiants ont changé, génération annulée.")

    # Écriture seulement après validation complète.
    OUTPUT.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    # Relecture du fichier produit pour vérifier qu'il est valide.
    with OUTPUT.open("r", encoding="utf-8") as f:
        check_rows = json.load(f)

    print("OK : V14 Spam générée.")
    print("Messages totaux :", len(check_rows))
    print("Messages révisés :", revised_count)
    print("Messages conservés sans modification :", len(check_rows) - revised_count)
    print("Familles révisées :", len(REVISIONS))
    print("Langues :", dict(Counter(row["language"] for row in check_rows)))
    print("Identifiants uniques :", len({row["id"] for row in check_rows}))
    print("Fichier créé :", OUTPUT.as_posix())
    print("V13 est conservée et n'a pas été modifiée.")


if __name__ == "__main__":
    main()
