
import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

SEED = 42

LANGUAGES = ("fr", "en", "ar")
CATEGORY = "spam"
SOURCE = "synthetic_v12_spam"

OUTPUT_PATH = Path(__file__).with_name(
    "synthetic_messages_v12_spam.json"
)


# ============================================================
# SCENARIOS
# 30 scénarios x 3 langues = 90 messages
#
# Tous les messages sont fictifs.
# Les liens, identifiants et codes ne sont pas réels.
# ============================================================

SCENARIOS = [

    (
        "fake_bank_security",
        "ALERTE : votre compte bancaire sera bloqué aujourd'hui. Cliquez sur ce lien fictif pour vérifier immédiatement vos informations personnelles.",
        "ALERT: your bank account will be blocked today. Click this fictional link to immediately verify your personal information.",
        "تحذير: سيتم إيقاف حسابكم البنكي اليوم. اضغطوا على هذا الرابط الوهمي للتحقق فوراً من معلوماتكم الشخصية."
    ),

    (
        "fake_prize",
        "Félicitations ! Vous avez été sélectionné pour recevoir un cadeau exceptionnel. Communiquez vos coordonnées pour réclamer votre récompense.",
        "Congratulations! You have been selected to receive an exceptional gift. Provide your contact details to claim your reward.",
        "تهانينا! تم اختياركم للحصول على هدية استثنائية. قدموا معلومات الاتصال الخاصة بكم للمطالبة بالجائزة."
    ),

    (
        "fake_lottery",
        "Votre numéro a remporté une somme importante à notre loterie internationale. Envoyez vos informations personnelles pour recevoir vos gains.",
        "Your number has won a large amount in our international lottery. Send your personal information to receive your winnings.",
        "لقد فاز رقمكم بمبلغ كبير في يانصيبنا الدولي. أرسلوا معلوماتكم الشخصية للحصول على الجائزة."
    ),

    (
        "fake_delivery_fee",
        "Votre colis est bloqué en raison de frais de livraison fictifs impayés. Effectuez immédiatement le paiement via notre lien pour recevoir votre commande.",
        "Your parcel is being held because of fictional unpaid delivery fees. Make the payment immediately through our link to receive your order.",
        "طردكم متوقف بسبب رسوم توصيل وهمية غير مدفوعة. قوموا بالدفع فوراً عبر الرابط للحصول على طلبكم."
    ),

    (
        "fake_account_suspension",
        "Votre compte sera définitivement supprimé dans quelques heures. Cliquez sur notre lien suspect pour éviter cette prétendue suspension.",
        "Your account will be permanently deleted in a few hours. Click our suspicious link to avoid this alleged suspension.",
        "سيتم حذف حسابكم نهائياً خلال ساعات قليلة. اضغطوا على رابطنا المشبوه لتجنب هذا الإيقاف المزعوم."
    ),

    (
        "fake_technical_support",
        "Votre ordinateur est infecté par plusieurs virus ! Contactez immédiatement notre faux service technique au numéro indiqué pour résoudre le problème.",
        "Your computer is infected with several viruses! Immediately contact our fake technical support service at the listed number to fix the problem.",
        "جهازكم مصاب بعدة فيروسات! اتصلوا فوراً بخدمة الدعم التقني الوهمية على الرقم المذكور لحل المشكلة."
    ),

    (
        "fake_refund",
        "Un remboursement exceptionnel vous attend. Pour recevoir cet argent, transmettez vos coordonnées bancaires à travers notre formulaire non officiel.",
        "An exceptional refund is waiting for you. To receive this money, submit your banking details through our unofficial form.",
        "هناك مبلغ استرداد استثنائي في انتظاركم. للحصول على هذا المال، أرسلوا بياناتكم البنكية عبر استمارتنا غير الرسمية."
    ),

    (
        "fake_job_offer",
        "Félicitations, votre candidature a été acceptée sans entretien ! Payez des frais de dossier pour obtenir immédiatement ce prétendu emploi.",
        "Congratulations, your application has been accepted without an interview! Pay an application fee to obtain this supposed job immediately.",
        "تهانينا، تم قبول ترشيحكم دون إجراء مقابلة! ادفعوا رسوم الملف للحصول فوراً على هذه الوظيفة المزعومة."
    ),

    (
        "fake_inheritance",
        "Une personne inconnue souhaite vous léguer une importante fortune. Envoyez vos documents personnels pour commencer cette procédure d'héritage fictive.",
        "An unknown person wants to leave you a large fortune. Send your personal documents to begin this fictional inheritance process.",
        "يرغب شخص مجهول في توريثكم ثروة كبيرة. أرسلوا وثائقكم الشخصية لبدء إجراءات الميراث الوهمية."
    ),

    (
        "fake_subscription_charge",
        "Votre abonnement sera facturé automatiquement si vous ne confirmez pas vos informations via ce lien non officiel. Agissez immédiatement.",
        "Your subscription will be charged automatically unless you confirm your information through this unofficial link. Act immediately.",
        "سيتم اقتطاع رسوم اشتراككم تلقائياً إذا لم تؤكدوا معلوماتكم عبر هذا الرابط غير الرسمي. تصرفوا فوراً."
    ),

    (
        "fake_social_account",
        "Votre compte sur les réseaux sociaux a été signalé. Pour éviter sa fermeture, transmettez votre mot de passe à notre prétendue équipe de vérification.",
        "Your social media account has been reported. To avoid closure, send your password to our alleged verification team.",
        "تم التبليغ عن حسابكم على مواقع التواصل الاجتماعي. لتجنب إغلاقه، أرسلوا كلمة المرور إلى فريق التحقق المزعوم."
    ),

    (
        "fake_charity",
        "Aidez une famille en difficulté en envoyant immédiatement un don sur ce compte personnel non vérifié. Chaque minute compte !",
        "Help a struggling family by immediately sending a donation to this unverified personal account. Every minute counts!",
        "ساعدوا أسرة تعاني من ظروف صعبة بإرسال تبرع فوراً إلى هذا الحساب الشخصي غير الموثوق. كل دقيقة مهمة!"
    ),

    (
        "fake_crypto_investment",
        "Investissez aujourd'hui dans notre placement fictif et doublez votre argent en quelques jours. Les gains sont prétendument garantis sans aucun risque.",
        "Invest today in our fictional investment scheme and double your money in a few days. Returns are supposedly guaranteed with no risk.",
        "استثمروا اليوم في مشروعنا الوهمي وضاعفوا أموالكم خلال أيام قليلة. الأرباح مضمونة حسب ادعائنا دون أي مخاطر."
    ),

    (
        "fake_urgent_invoice",
        "DERNIER RAPPEL : une facture fictive reste impayée. Réglez immédiatement le montant demandé via ce lien suspect pour éviter des poursuites.",
        "FINAL REMINDER: a fictional invoice remains unpaid. Immediately pay the requested amount through this suspicious link to avoid legal action.",
        "تذكير أخير: توجد فاتورة وهمية غير مدفوعة. ادفعوا المبلغ المطلوب فوراً عبر هذا الرابط المشبوه لتجنب الإجراءات القانونية."
    ),

    (
        "fake_delivery_confirmation",
        "Votre livraison nécessite une confirmation urgente. Saisissez vos informations personnelles sur cette page non officielle pour recevoir votre colis.",
        "Your delivery requires urgent confirmation. Enter your personal information on this unofficial page to receive your parcel.",
        "تتطلب عملية التوصيل تأكيداً عاجلاً. أدخلوا معلوماتكم الشخصية في هذه الصفحة غير الرسمية لاستلام الطرد."
    ),

    (
        "fake_bank_reward",
        "Votre banque vous offre une récompense exceptionnelle. Pour la recevoir, transmettez votre numéro de carte et votre code confidentiel à notre faux conseiller.",
        "Your bank is offering you an exceptional reward. To receive it, provide your card number and PIN to our fake advisor.",
        "يقدم لكم بنككم مكافأة استثنائية. للحصول عليها، أرسلوا رقم بطاقتكم والرمز السري إلى مستشارنا الوهمي."
    ),

    (
        "fake_password_reset",
        "Une activité suspecte a été détectée sur votre compte. Réinitialisez votre mot de passe immédiatement à travers ce lien non vérifié.",
        "Suspicious activity has been detected on your account. Reset your password immediately through this unverified link.",
        "تم اكتشاف نشاط مشبوه في حسابكم. أعيدوا تعيين كلمة المرور فوراً عبر هذا الرابط غير الموثوق."
    ),

    (
        "fake_celebrity_giveaway",
        "Un célèbre influenceur vous a choisi pour recevoir un cadeau coûteux. Payez uniquement les frais fictifs de livraison pour le récupérer.",
        "A famous influencer has selected you to receive an expensive gift. Pay only the fictional delivery fee to collect it.",
        "اختاركم مؤثر مشهور للحصول على هدية باهظة الثمن. ادفعوا فقط رسوم التوصيل الوهمية لاستلامها."
    ),

    (
        "fake_tax_refund",
        "Vous êtes éligible à un remboursement fiscal exceptionnel. Remplissez notre faux formulaire avec vos coordonnées bancaires pour recevoir le montant.",
        "You are eligible for an exceptional tax refund. Complete our fake form with your banking details to receive the amount.",
        "أنتم مؤهلون لاسترداد ضريبي استثنائي. املؤوا استمارتنا الوهمية ببياناتكم البنكية للحصول على المبلغ."
    ),

    (
        "fake_account_verification",
        "Votre identité doit être vérifiée immédiatement. Envoyez une copie de votre pièce d'identité à cette adresse non officielle sous peine de blocage.",
        "Your identity must be verified immediately. Send a copy of your identity document to this unofficial address or face account suspension.",
        "يجب التحقق من هويتكم فوراً. أرسلوا نسخة من وثيقة هويتكم إلى هذا العنوان غير الرسمي وإلا سيتم تعليق الحساب."
    ),

    (
        "fake_prize_delivery",
        "Votre cadeau gagné lors d'un concours inexistant est prêt. Payez les frais de traitement fictifs pour organiser son expédition.",
        "The gift you supposedly won in a nonexistent contest is ready. Pay the fictional processing fee to arrange its shipment.",
        "أصبحت الهدية التي فزتم بها في مسابقة غير موجودة جاهزة. ادفعوا رسوم المعالجة الوهمية لترتيب شحنها."
    ),

    (
        "fake_loan_approval",
        "Votre prêt a été approuvé sans étude de dossier. Versez des frais anticipés à notre intermédiaire non vérifié pour débloquer les fonds.",
        "Your loan has been approved without any application review. Pay an upfront fee to our unverified intermediary to release the funds.",
        "تمت الموافقة على قرضكم دون دراسة الملف. ادفعوا رسوماً مسبقة إلى وسيطنا غير الموثوق لتحرير الأموال."
    ),

    (
        "fake_mobile_operator",
        "Votre ligne téléphonique sera désactivée aujourd'hui. Envoyez votre code de vérification à notre faux service client pour conserver votre numéro.",
        "Your phone line will be deactivated today. Send your verification code to our fake customer service team to keep your number.",
        "سيتم تعطيل خطكم الهاتفي اليوم. أرسلوا رمز التحقق إلى خدمة العملاء الوهمية للاحتفاظ برقمكم."
    ),

    (
        "fake_gift_card",
        "Vous avez gagné une carte cadeau d'une valeur importante. Pour l'activer, communiquez vos informations personnelles sur notre page non officielle.",
        "You have won a valuable gift card. To activate it, provide your personal information on our unofficial page.",
        "لقد فزتم ببطاقة هدايا ذات قيمة مهمة. لتفعيلها، قدموا معلوماتكم الشخصية على صفحتنا غير الرسمية."
    ),

    (
        "fake_payment_dispute",
        "Un paiement fictif a été effectué depuis votre compte. Pour l'annuler, cliquez sur ce lien suspect et transmettez immédiatement vos données bancaires.",
        "A fictional payment has been made from your account. To cancel it, click this suspicious link and immediately provide your banking details.",
        "تم إجراء عملية دفع وهمية من حسابكم. لإلغائها، اضغطوا على هذا الرابط المشبوه وأرسلوا بياناتكم البنكية فوراً."
    ),

    (
        "fake_immigration_service",
        "Votre dossier administratif sera prétendument accéléré si vous payez des frais supplémentaires à notre intermédiaire non autorisé.",
        "Your administrative application will supposedly be expedited if you pay additional fees to our unauthorized intermediary.",
        "سيتم تسريع ملفكم الإداري حسب الادعاء إذا دفعتم رسوماً إضافية إلى وسيطنا غير المرخص."
    ),

    (
        "fake_prize_deadline",
        "Dernière chance ! Votre récompense fictive expirera dans quelques minutes. Cliquez immédiatement pour la réclamer avant sa prétendue annulation.",
        "Last chance! Your fictional reward will expire in a few minutes. Click immediately to claim it before it is supposedly cancelled.",
        "الفرصة الأخيرة! ستنتهي صلاحية مكافأتكم الوهمية خلال دقائق. اضغطوا فوراً للمطالبة بها قبل إلغائها المزعوم."
    ),

    (
        "fake_remote_job",
        "Travaillez depuis votre domicile et gagnez une somme élevée chaque jour sans expérience. Envoyez vos coordonnées bancaires pour commencer.",
        "Work from home and earn a large amount every day without experience. Send your banking details to get started.",
        "اعملوا من المنزل واكسبوا مبلغاً كبيراً كل يوم دون خبرة. أرسلوا بياناتكم البنكية للبدء."
    ),

    (
        "fake_technical_invoice",
        "Votre licence logicielle va expirer. Payez immédiatement le renouvellement auprès de notre faux service pour éviter une interruption.",
        "Your software license is about to expire. Immediately pay for renewal through our fake service to avoid interruption.",
        "ستنتهي صلاحية رخصة البرنامج الخاصة بكم قريباً. ادفعوا رسوم التجديد فوراً عبر خدمتنا الوهمية لتجنب الانقطاع."
    ),

    (
        "fake_personal_data_request",
        "Vous avez été sélectionné pour une vérification exceptionnelle. Envoyez votre adresse, votre date de naissance et vos informations bancaires pour confirmer votre identité.",
        "You have been selected for an exceptional verification. Send your address, date of birth, and banking information to confirm your identity.",
        "تم اختياركم لإجراء تحقق استثنائي. أرسلوا عنوانكم وتاريخ ميلادكم ومعلوماتكم البنكية لتأكيد هويتكم."
    ),

]


# ============================================================
# NORMALISATION
# ============================================================

def normalize_text(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s]", "", text)
    return text


# ============================================================
# GENERATION
# ============================================================

def generate_messages():
    rows = []

    for family, fr_text, en_text, ar_text in SCENARIOS:
        translations = {
            "fr": fr_text,
            "en": en_text,
            "ar": ar_text,
        }

        for language in LANGUAGES:
            rows.append({
                "id": f"v12_spam_{family}_{language}",
                "content": translations[language],
                "category": CATEGORY,
                "language": language,
                "template_family": family,
                "template_group": family,
                "urgency": None,
                "sentiment": None,
                "source": SOURCE,
            })

    random.Random(SEED).shuffle(rows)

    return rows


# ============================================================
# STRUCTURAL AUDIT
# ============================================================

def audit_messages(rows):
    errors = []

    scenario_names = [scenario[0] for scenario in SCENARIOS]
    expected_families = set(scenario_names)

    if len(scenario_names) != len(expected_families):
        errors.append("Noms de scénarios dupliqués dans SCENARIOS")

    if len(rows) != 90:
        errors.append(
            f"Nombre de messages incorrect : {len(rows)} au lieu de 90"
        )

    if len(scenario_names) != 30:
        errors.append(
            f"Nombre de scénarios incorrect : {len(scenario_names)} au lieu de 30"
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

    for index, row in enumerate(rows):
        missing = required_fields - set(row.keys())

        if missing:
            errors.append(
                f"Message {index}: champs manquants {sorted(missing)}"
            )

    # Identifiants uniques
    ids = [row.get("id") for row in rows]

    if len(ids) != len(set(ids)):
        errors.append("Identifiants dupliqués")

    # Catégorie, langue, source et champs
    for row in rows:

        if row.get("category") != CATEGORY:
            errors.append(
                f"{row.get('id')}: catégorie incorrecte"
            )

        if row.get("language") not in LANGUAGES:
            errors.append(
                f"{row.get('id')}: langue incorrecte"
            )

        if row.get("source") != SOURCE:
            errors.append(
                f"{row.get('id')}: source incorrecte"
            )

        if row.get("template_group") != row.get("template_family"):
            errors.append(
                f"{row.get('id')}: template_group incorrect"
            )

        if row.get("urgency") is not None:
            errors.append(
                f"{row.get('id')}: urgency devrait être None"
            )

        if row.get("sentiment") is not None:
            errors.append(
                f"{row.get('id')}: sentiment devrait être None"
            )

        if (
            not isinstance(row.get("content"), str)
            or not row["content"].strip()
        ):
            errors.append(
                f"{row.get('id')}: contenu vide ou invalide"
            )

    # Familles et langues
    family_languages = defaultdict(list)

    for row in rows:
        family_languages[row.get("template_family")].append(
            row.get("language")
        )

    actual_families = set(family_languages)

    if actual_families != expected_families:
        errors.append(
            "Familles incorrectes : "
            f"manquantes={sorted(expected_families - actual_families)}, "
            f"inattendues={sorted(actual_families - expected_families)}"
        )

    for family, languages in family_languages.items():
        if Counter(languages) != Counter(LANGUAGES):
            errors.append(
                f"{family}: langues incorrectes {Counter(languages)}"
            )

    # Vérification des traductions
    for family, fr_text, en_text, ar_text in SCENARIOS:

        expected_translations = {
            "fr": fr_text,
            "en": en_text,
            "ar": ar_text,
        }

        family_rows = [
            row for row in rows
            if row.get("template_family") == family
        ]

        for row in family_rows:
            language = row.get("language")

            if (
                language not in expected_translations
                or row.get("content") != expected_translations[language]
            ):
                errors.append(
                    f"{family}: traduction incorrecte pour {language}"
                )

    # Doublons exacts et normalisés
    normalized_contents = [
        normalize_text(row["content"])
        for row in rows
        if isinstance(row.get("content"), str)
    ]

    if len(normalized_contents) != len(set(normalized_contents)):
        errors.append("Doublons exacts/normalisés détectés")

    return errors


# ============================================================
# MAIN
# ============================================================

def main():

    rows = generate_messages()

    errors = audit_messages(rows)

    if errors:
        print("\n=== ERREURS D'AUDIT V12 SPAM ===")

        for error in errors:
            print(f"- {error}")

        raise SystemExit(
            "\nGénération interrompue : audit non validé."
        )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_PATH.open("w", encoding="utf-8") as file:
        json.dump(
            rows,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("\n=== AUDIT STRUCTUREL V12 SPAM ===")
    print(f"Messages : {len(rows)}")
    print(f"Scénarios : {len(SCENARIOS)}")
    print(
        f"Langues : {dict(Counter(row['language'] for row in rows))}"
    )
    print(
        f"Catégories : {dict(Counter(row['category'] for row in rows))}"
    )
    print(
        f"Familles : {len(set(row['template_family'] for row in rows))}"
    )
    print("Doublons exacts/normalisés : 0")
    print("Identifiants uniques : OK")
    print("Champs obligatoires : OK")
    print("Traductions vérifiées : OK")
    print("3 langues par famille : OK")
    print("Urgency/sentiment : non annotés")
    print("Audit structurel : OK")
    print(f"\nFichier créé : {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
