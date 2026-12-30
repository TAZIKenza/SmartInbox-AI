
import argparse
import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path




OUTPUT_FILE = Path(
    "simulation/synthetic_messages_v12_notification.json"
)

LANGUAGES = ("fr", "en", "ar")
CATEGORY = "notification"
SOURCE = "synthetic_v12_notification"


# Chaque famille représente un scénario de notification.
# Les trois textes sont des traductions du même événement.
SCENARIOS = [

    (
        "appointment_reminder",
        "Rappel de rendez-vous — Votre rendez-vous est prévu demain à 10 h. Si vous ne pouvez pas être présent, vous pouvez modifier l'horaire depuis votre espace client.",
        "Appointment reminder — Your appointment is scheduled for tomorrow at 10 a.m. If you cannot attend, you can change the time from your customer account.",
        "تذكير بالموعد — موعدك محدد غدًا على الساعة العاشرة صباحًا. إذا تعذر عليك الحضور، يمكنك تغيير الموعد من حسابك."
    ),


    (
    "request_received",
    "Confirmation de réception — Votre demande d'information concernant les fonctionnalités de notre service a bien été reçue. Elle a été enregistrée sous la référence DEM-2048. Ce message confirme uniquement sa réception.",
    "Request received — Your inquiry about our service features has been received. It has been registered under reference DEM-2048. This message only confirms receipt of your inquiry.",
    "تأكيد استلام الطلب — توصلنا باستفسارك حول خصائص خدمتنا، وتم تسجيله تحت الرقم DEM-2048. تؤكد هذه الرسالة استلام الاستفسار فقط."
    ),


    (
        "parcel_shipped",
        "Votre colis a été expédié — Le transporteur a pris en charge votre commande. Vous pourrez consulter son acheminement à partir de votre espace de suivi.",
        "Your parcel has been dispatched — The carrier has collected your order. You can check its progress from your tracking account.",
        "تم شحن طردك — تسلمت شركة النقل طلبك، ويمكنك متابعة مراحل توصيله من خلال حساب التتبع."
    ),

    (
        "account_locked",
        "Sécurité du compte — Après plusieurs saisies incorrectes du mot de passe, l'accès à votre espace a été temporairement suspendu. Vous pourrez réessayer après la période de blocage indiquée sur la page de connexion.",
        "Account security — After several incorrect password entries, access to your account has been temporarily suspended. You can try again after the lockout period shown on the sign-in page.",
        "أمان الحساب — بعد إدخال كلمة مرور غير صحيحة عدة مرات، تم تعليق الوصول إلى حسابك مؤقتًا. يمكنك المحاولة مجددًا بعد انتهاء مدة القفل الموضحة في صفحة تسجيل الدخول."
    ),

    (
        "account_profile_updated",
        "Coordonnées modifiées — L'adresse postale associée à votre compte a été mise à jour depuis votre espace personnel. Cette modification sera prise en compte pour vos prochains courriers.",
        "Contact details updated — The postal address linked to your account has been updated through your personal account. This change will apply to future correspondence.",
        "تم تحديث بيانات الاتصال — تم تغيير العنوان البريدي المرتبط بحسابك من خلال فضائك الشخصي. وسيتم اعتماد هذا التغيير في المراسلات القادمة."
    ),

    (
        "password_changed",
        "Confirmation de modification — Le mot de passe de votre espace personnel a été modifié avec succès depuis les paramètres du compte. La prochaine connexion devra utiliser le nouveau mot de passe.",
        "Password change confirmation — The password for your personal account was successfully changed through the account settings. Your next sign-in must use the new password.",
        "تأكيد تغيير كلمة المرور — تم تغيير كلمة المرور الخاصة بحسابك الشخصي بنجاح من خلال إعدادات الحساب. يجب استخدام كلمة المرور الجديدة عند تسجيل الدخول القادم."
    ),

    (
        "subscription_receipt",
        "Renouvellement enregistré — Le renouvellement mensuel de votre abonnement a été effectué le 10 décembre. Le justificatif correspondant est disponible dans votre historique de facturation.",
        "Renewal recorded — Your monthly subscription was renewed on December 10. The corresponding receipt is available in your billing history.",
        "تم تسجيل التجديد — تم تجديد اشتراكك الشهري يوم 10 ديسمبر. وأصبح الإيصال الخاص بهذه العملية متاحًا في سجل الفواتير."
    ),


    (
    "delivery_attempt",
    "Tentative de livraison — Le livreur s'est présenté à l'adresse indiquée, mais n'a pas pu vous remettre le colis. Une nouvelle tentative sera effectuée le prochain jour ouvrable.",
    "Delivery attempt — The courier arrived at the provided address but could not hand over your parcel. Another delivery attempt will be made on the next business day.",
    "محاولة التسليم — وصل عامل التوصيل إلى العنوان المحدد، لكنه لم يتمكن من تسليم الطرد إليك. ستتم محاولة التسليم مرة أخرى في يوم العمل التالي."
    ),


    (
        "booking_confirmed",
        "Réservation confirmée — Votre réservation est enregistrée pour le 18 décembre à 15 h. Vous trouverez les détails dans votre espace de réservation.",
        "Booking confirmed — Your booking is registered for December 18 at 3 p.m. You can find the details in your booking account.",
        "تم تأكيد الحجز — تم تسجيل حجزك ليوم 18 ديسمبر على الساعة الثالثة بعد الزوال. يمكنك الاطلاع على التفاصيل في حساب الحجوزات."
    ),


    (
    "document_available",
    "Document disponible — Le relevé mensuel de votre compte est maintenant généré automatiquement. Vous pouvez le consulter et le télécharger depuis la rubrique dédiée de votre espace client.",
    "Document available — Your monthly account statement has now been generated automatically. You can view and download it from the dedicated section of your customer account.",
    "الوثيقة متاحة — تم إنشاء كشف حسابك الشهري تلقائيًا. يمكنك الاطلاع عليه وتنزيله من القسم المخصص في حسابك."
    ),



    (
    "service_maintenance",
    "Maintenance programmée — Une interruption temporaire de notre service est prévue dimanche entre 2 h et 3 h pour une opération de maintenance planifiée. Cette intervention est annoncée à l'avance afin de vous permettre d'organiser votre utilisation du service.",
    "Scheduled maintenance — A temporary interruption of our service is planned for Sunday between 2 a.m. and 3 a.m. due to scheduled maintenance. This notice is provided in advance so you can plan your use of the service.",
    "صيانة مجدولة — من المقرر أن تتوقف خدمتنا مؤقتًا يوم الأحد بين الساعة الثانية والثالثة صباحًا بسبب أعمال صيانة مخطط لها. نبلغكم بهذا التوقف مسبقًا حتى تتمكنوا من تنظيم استخدامكم للخدمة."
    ),


    (
        "login_alert",
        "Alerte de connexion — Une connexion à votre compte a été enregistrée depuis une ville différente de celle de vos connexions habituelles. Si vous ne reconnaissez pas cette activité, consultez l'historique de sécurité de votre compte.",
        "Sign-in alert — A sign-in to your account was recorded from a city different from your usual locations. If you do not recognize this activity, review your account security history.",
        "تنبيه تسجيل الدخول — تم تسجيل دخول إلى حسابك من مدينة تختلف عن المواقع التي تستخدمها عادةً. إذا لم تتعرف على هذا النشاط، يرجى مراجعة سجل الأمان الخاص بحسابك."
    ),

    (
        "refund_processed",
        "Remboursement effectué — Le remboursement de 185 MAD a été traité. Le montant sera crédité sur le moyen de paiement utilisé lors de l'achat, selon les délais bancaires.",
        "Refund processed — Your refund of MAD 185 has been processed. The amount will be credited to the original payment method, subject to bank processing times.",
        "تمت معالجة استرداد المبلغ — تمت معالجة استرداد 185 درهمًا، وسيتم تحويل المبلغ إلى وسيلة الدفع الأصلية وفقًا للمدة التي يستغرقها البنك."
    ),


    (
    "form_submission",
    "Formulaire envoyé — Votre formulaire de mise à jour de vos préférences a été transmis automatiquement avec succès. Une copie de votre soumission est disponible dans votre espace de suivi.",
    "Form submitted — Your preference update form has been successfully submitted automatically. A copy of your submission is available in your tracking account.",
    "تم إرسال الاستمارة — تم إرسال استمارة تحديث تفضيلاتك بنجاح وبشكل تلقائي. يمكنك الاطلاع على نسخة منها في حساب متابعة الطلبات."
    ),


    (
        "storage_limit",
        "Capacité de stockage — L'espace utilisé dans votre compte atteint actuellement 90 % de la capacité disponible. Certains nouveaux fichiers pourraient ne plus être enregistrés si l'espace restant est entièrement utilisé.",
        "Storage capacity — The space used in your account has reached 90% of the available capacity. Some new files may no longer be saved if all remaining space is used.",
        "سعة التخزين — وصلت المساحة المستخدمة في حسابك حاليًا إلى 90 بالمائة من السعة المتاحة. قد يتعذر حفظ ملفات جديدة إذا تم استهلاك المساحة المتبقية بالكامل."
    ),

    (
        "payment_failed",
        "Paiement non abouti — Le prélèvement prévu aujourd'hui n'a pas pu être effectué. Vous pouvez vérifier les informations de paiement depuis votre compte.",
        "Payment unsuccessful — The payment scheduled for today could not be completed. You can check your payment details in your account.",
        "تعذر إتمام الدفع — لم نتمكن من تنفيذ عملية الدفع المقررة اليوم. يمكنك التحقق من معلومات الدفع من خلال حسابك."
    ),

    (
        "service_restored",
        "Service rétabli — L'interruption signalée précédemment est terminée. Vous pouvez à nouveau accéder normalement à votre espace en ligne.",
        "Service restored — The previously reported interruption has ended. You can now access your online account as usual.",
        "عودة الخدمة — انتهى الانقطاع الذي تم الإبلاغ عنه سابقًا. يمكنك الآن استخدام حسابك الإلكتروني بشكل طبيعي."
    ),

    (
        "ticket_resolved",
        "Demande clôturée — Votre demande d'assistance a été traitée et marquée comme résolue. Si le problème persiste, vous pouvez rouvrir le dossier.",
        "Support request closed — Your support request has been handled and marked as resolved. If the issue persists, you can reopen the case.",
        "تم إغلاق طلب الدعم — تمت معالجة طلب المساعدة الخاص بك وتحديده على أنه محلول. إذا استمرت المشكلة، يمكنك إعادة فتح الملف."
    ),


    (
    "ticket_received",
    "Ticket technique créé — Votre signalement concernant un dysfonctionnement de l'application mobile a été enregistré sous la référence SUP-7316. Un ticket a été ouvert automatiquement auprès du support technique. Vous recevrez une notification lorsque son statut évoluera.",
    "Technical support ticket created — Your report about a malfunction in the mobile application has been registered under reference SUP-7316. A ticket has been automatically opened with technical support. You will receive a notification when its status changes.",
    "تم إنشاء تذكرة دعم تقني — تم تسجيل بلاغك بشأن خلل في تطبيق الهاتف تحت الرقم SUP-7316. تم فتح تذكرة تلقائيًا لدى فريق الدعم التقني. ستتلقى إشعارًا عند تغيير حالتها."
    ),


    (
        "delivery_rescheduled",
        "Livraison reportée — En raison d'un problème logistique, la livraison de votre commande est reportée au 20 décembre. Les informations de suivi seront actualisées.",
        "Delivery rescheduled — Due to a logistics issue, your order delivery has been postponed to December 20. The tracking information will be updated.",
        "تأجيل التسليم — بسبب مشكلة لوجستية، تم تأجيل تسليم طلبك إلى 20 ديسمبر. سيتم تحديث معلومات التتبع."
    ),

    (
        "appointment_cancelled",
        "Annulation de rendez-vous — Le rendez-vous prévu le 19 décembre a été annulé. Vous pouvez consulter les créneaux disponibles pour en choisir un autre.",
        "Appointment cancelled — The appointment scheduled for December 19 has been cancelled. You can check the available time slots to book another one.",
        "إلغاء الموعد — تم إلغاء الموعد المقرر ليوم 19 ديسمبر. يمكنك الاطلاع على الأوقات المتاحة لاختيار موعد آخر."
    ),

    (
        "waiting_list_update",
        "Liste d'attente — Une place vient de se libérer pour l'activité à laquelle vous êtes inscrit. Vous pouvez confirmer votre participation depuis votre espace.",
        "Waiting list update — A place has become available for the activity you registered for. You can confirm your participation from your account.",
        "تحديث قائمة الانتظار — أصبح هناك مكان شاغر في النشاط الذي سجلت فيه. يمكنك تأكيد مشاركتك من خلال حسابك."
    ),

    (
        "backup_completed",
        "Sauvegarde terminée — La sauvegarde automatique de vos données s'est achevée correctement. La dernière copie est datée d'aujourd'hui à 03 h 15.",
        "Backup completed — The automatic backup of your data finished successfully. The latest copy is dated today at 3:15 a.m.",
        "اكتمل النسخ الاحتياطي — انتهت عملية النسخ الاحتياطي التلقائي لبياناتك بنجاح. يعود تاريخ آخر نسخة إلى اليوم على الساعة الثالثة والربع صباحًا."
    ),

    (
        "sync_failed",
        "Synchronisation interrompue — Certains fichiers n'ont pas pu être synchronisés en raison d'une connexion instable. La synchronisation reprendra lorsque la connexion sera rétablie.",
        "Sync interrupted — Some files could not be synchronized because the connection was unstable. Synchronization will resume once the connection is restored.",
        "توقفت المزامنة — تعذرت مزامنة بعض الملفات بسبب عدم استقرار الاتصال. ستُستأنف المزامنة عند استعادة الاتصال."
    ),

    (
        "new_device_connected",
        "Nouvel appareil enregistré — Vous avez autorisé l'ajout d'un nouvel ordinateur à votre liste d'appareils de confiance. Cet appareil apparaît désormais dans les paramètres de sécurité de votre compte.",
        "New device registered — You approved the addition of a new computer to your trusted devices list. This device now appears in your account security settings.",
        "تم تسجيل جهاز جديد — لقد وافقت على إضافة حاسوب جديد إلى قائمة أجهزتك الموثوقة. أصبح هذا الجهاز ظاهرًا الآن في إعدادات أمان حسابك."
    ),

    (
        "verification_code",
        "Validation de connexion — Pour terminer la connexion à votre espace personnel, saisissez le code temporaire 482913 sur la page que vous venez d'ouvrir. Ce code expire dans cinq minutes et ne doit être communiqué à personne.",
        "Sign-in verification — To complete your sign-in, enter the temporary code 482913 on the page you just opened. The code expires in five minutes and must not be shared with anyone.",
        "التحقق من تسجيل الدخول — لإتمام الدخول إلى حسابك الشخصي، أدخل الرمز المؤقت 482913 في الصفحة التي فتحتها للتو. تنتهي صلاحية الرمز بعد خمس دقائق، ويجب عدم مشاركته مع أي شخص."
    ),

    (
        "invoice_available",
        "Facture d'électricité disponible — Votre facture de consommation pour la période de novembre est prête. Vous pouvez consulter le montant à régler et télécharger le document depuis votre espace client.",
        "Electricity bill available — Your electricity bill for November is ready. You can review the amount due and download the document from your customer account.",
        "فاتورة الكهرباء متاحة — أصبحت فاتورة استهلاك الكهرباء الخاصة بشهر نوفمبر جاهزة. يمكنك الاطلاع على المبلغ المستحق وتنزيل الوثيقة من حسابك."
    ),

    (
        "payment_confirmation",
        "Paiement de réservation confirmé — Le règlement de 420 MAD correspondant à votre réservation a bien été accepté. Votre confirmation de réservation est maintenant disponible dans votre espace client.",
        "Booking payment confirmed — The payment of MAD 420 for your reservation has been accepted. Your booking confirmation is now available in your customer account.",
        "تم تأكيد دفع الحجز — تم قبول المبلغ البالغ 420 درهمًا الخاص بحجزك. أصبح تأكيد الحجز متاحًا الآن في حسابك."
    ),

    (
        "data_export_ready",
        "Export de données disponible — Le fichier contenant une copie de vos données personnelles est prêt. Vous pouvez le télécharger depuis la rubrique dédiée de votre compte pendant la période de disponibilité indiquée.",
        "Data export ready — The file containing a copy of your personal data is ready. You can download it from the relevant section of your account during the stated availability period.",
        "تصدير البيانات جاهز — أصبح الملف الذي يحتوي على نسخة من بياناتك الشخصية جاهزًا. يمكنك تنزيله من القسم المخصص في حسابك خلال فترة الإتاحة المحددة."
    ),

    (
        "warranty_expiry_notice",
        "Fin de garantie — La garantie associée à votre appareil prendra fin le 31 décembre. Vous pouvez consulter les informations relatives à sa couverture dans votre espace client.",
        "Warranty expiry notice — The warranty associated with your device will end on December 31. You can review the coverage information in your customer account.",
        "إشعار انتهاء الضمان — سينتهي الضمان المرتبط بجهازك في 31 ديسمبر. يمكنك الاطلاع على معلومات التغطية من خلال حسابك."
    ),

]


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def generate_rows(seed: int):
    random.seed(seed)
    rows = []

    for family, fr_text, en_text, ar_text in SCENARIOS:
        translations = {
            "fr": fr_text,
            "en": en_text,
            "ar": ar_text,
        }

        for language in LANGUAGES:
            rows.append({
                "id": f"v12_notification_{family}_{language}",
                "content": translations[language],
                "category": CATEGORY,
                "language": language,
                "template_family": family,
                "template_group": family,
                "urgency": None,
                "sentiment": None,
                "source": SOURCE,
            })

    random.shuffle(rows)
    return rows


def audit(rows):
    errors = []

    # Vérification du nombre de scénarios
    if len(SCENARIOS) != 30:
        errors.append(
            f"Il faut exactement 30 scénarios, trouvé : {len(SCENARIOS)}"
        )

    # Vérification des noms de familles
    scenario_names = [scenario[0] for scenario in SCENARIOS]

    if len(scenario_names) != len(set(scenario_names)):
        errors.append("Noms de familles dupliqués dans SCENARIOS")

    # Vérification du nombre total de messages
    expected_count = 30 * len(LANGUAGES)

    if len(rows) != expected_count:
        errors.append(
            f"Nombre de messages incorrect : {len(rows)} au lieu de {expected_count}"
        )

    # Vérification des identifiants
    ids = [row["id"] for row in rows]

    if len(ids) != len(set(ids)):
        errors.append("Identifiants dupliqués détectés")

    # Vérification des champs obligatoires
    required_fields = [
        "id",
        "content",
        "category",
        "language",
        "template_family",
        "template_group",
        "urgency",
        "sentiment",
        "source",
    ]

    for index, row in enumerate(rows):

        for field in required_fields:
            if field not in row:
                errors.append(
                    f"Ligne {index}: champ absent '{field}'"
                )

        if not isinstance(row.get("content"), str) or not row["content"].strip():
            errors.append(f"Ligne {index}: contenu vide ou invalide")

        if row.get("category") != CATEGORY:
            errors.append(f"Ligne {index}: catégorie incorrecte")

        if row.get("language") not in LANGUAGES:
            errors.append(f"Ligne {index}: langue incorrecte")

        if row.get("source") != SOURCE:
            errors.append(f"Ligne {index}: source incorrecte")

    # Vérification de la répartition linguistique
    language_counts = Counter(
        row["language"] for row in rows
    )

    expected_languages = Counter({
        "fr": 30,
        "en": 30,
        "ar": 30,
    })

    if language_counts != expected_languages:
        errors.append(
            f"Répartition linguistique incorrecte : {language_counts}"
        )

    # Vérification des familles
    family_languages = defaultdict(list)
    family_categories = defaultdict(set)


    for row in rows:
        family = row["template_family"]

        family_languages[family].append(row["language"])
        family_categories[family].add(row["category"])
    # Vérification des familles autorisées
    expected_families = set(scenario_names)
    actual_families = set(family_languages)

    if actual_families != expected_families:
        errors.append(
            "Les familles présentes dans les données "
            "ne correspondent pas aux scénarios déclarés"
        )

    if len(family_languages) != 30:
        errors.append(
            f"Nombre de familles incorrect : {len(family_languages)} au lieu de 30"
        )

    for family, languages in family_languages.items():

        if Counter(languages) != Counter(LANGUAGES):
            errors.append(
                f"{family}: traductions manquantes ou en double"
            )

        if family_categories[family] != {CATEGORY}:
            errors.append(
                f"{family}: catégorie incohérente"
            )

    # Vérification des langues attendues
    for family, fr_text, en_text, ar_text in SCENARIOS:

        expected_translations = {
        "fr": fr_text,
        "en": en_text,
        "ar": ar_text,
        }

        family_rows = [
        row for row in rows
        if row["template_family"] == family
        ]

        for row in family_rows:
            language = row["language"]

            if (
                language not in expected_translations
                or row["content"] != expected_translations[language]
            ):
                errors.append(
                    f"{family}: traduction incorrecte pour {language}"
                )

    # Vérification des identifiants de famille et groupes
    for row in rows:
        if row["template_family"] != row["template_group"]:
            errors.append(
                f"{row['id']}: template_group différent de template_family"
            )

    # Vérification des doublons de texte
    normalized = [
        normalize_text(row["content"])
        for row in rows
    ]

    duplicates = len(normalized) - len(set(normalized))

    if duplicates:
        errors.append(
            f"{duplicates} doublon(s) exact(s) ou normalisé(s)"
        )

    return errors


def main():

    parser = argparse.ArgumentParser(
        description="Génération du jeu synthétique V12 - notification"
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42
    )

    args = parser.parse_args()

    rows = generate_rows(args.seed)
    errors = audit(rows)

    if errors:
        print("\nÉCHEC DE L'AUDIT")

        for error in errors:
            print(f"- {error}")

        raise SystemExit(1)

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

    print("\n=== V12 NOTIFICATION : GÉNÉRATION TERMINÉE ===")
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
    print("Doublons : 0")
    print("Champs obligatoires : OK")
    print("Traductions par famille : 3")
    print(f"\nFichier créé : {OUTPUT_FILE}")
    print("Audit structurel : OK")


if __name__ == "__main__":
    main()
