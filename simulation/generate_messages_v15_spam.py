import json
from collections import Counter, defaultdict
from pathlib import Path

SOURCE = Path("simulation/synthetic_messages_v14_spam.json")
OUTPUT = Path("simulation/synthetic_messages_v15_spam.json")

# Révision ciblée : seuls les contenus des familles ci-dessous changent.
# Les identifiants, catégories, langues et autres métadonnées sont conservés.
REVISIONS = {
    "fake_account_verification": {
        "fr": "Votre compte ne pourra plus être utilisé tant que votre identité n'aura pas été confirmée. Répondez à ce courriel avec une photo recto verso de votre pièce d'identité avant ce soir.",
        "en": "Your account cannot be used until your identity is confirmed. Reply to this email with photos of both sides of your identity document before tonight.",
        "ar": "لن تتمكنوا من استخدام حسابكم قبل تأكيد هويتكم. أجيبوا عن هذه الرسالة بصورتين لوجهي وثيقة هويتكم قبل مساء اليوم.",
    },
    "fake_celebrity_giveaway": {
        "fr": "Vous avez été choisi pour recevoir un cadeau offert aux abonnés de notre campagne. Pour organiser l'envoi, réglez les frais demandés à l'aide du lien joint.",
        "en": "You have been selected to receive a gift offered to followers of our campaign. To arrange delivery, pay the requested fee using the attached link.",
        "ar": "تم اختياركم للحصول على هدية مخصصة لمتابعي حملتنا. لترتيب إرسالها، ادفعوا الرسوم المطلوبة عبر الرابط المرفق.",
    },
    "fake_charity": {
        "fr": "Une famille a besoin d'aide aujourd'hui. Envoyez votre contribution directement sur le portefeuille indiqué dans ce message ; les dons doivent être transférés dans l'heure.",
        "en": "A family needs help today. Send your contribution directly to the wallet listed in this message; donations must be transferred within the hour.",
        "ar": "تحتاج أسرة إلى المساعدة اليوم. أرسلوا مساهمتكم مباشرة إلى المحفظة المذكورة في هذه الرسالة؛ يجب تحويل التبرعات خلال ساعة.",
    },
    "fake_delivery_confirmation": {
        "fr": "La livraison de votre colis est suspendue. Pour programmer un nouveau passage, confirmez votre adresse et les coordonnées de votre carte bancaire sur la page indiquée.",
        "en": "Delivery of your parcel has been put on hold. To schedule another attempt, confirm your address and bank card details on the page provided.",
        "ar": "تم تعليق تسليم طردكم. لتحديد موعد توصيل جديد، أكدوا عنوانكم وبيانات بطاقتكم البنكية في الصفحة المشار إليها.",
    },
    "fake_gift_card": {
        "fr": "Votre carte cadeau de 250 € est prête à être activée. Pour recevoir le code, saisissez vos coordonnées bancaires et réglez les frais d'activation sur notre page.",
        "en": "Your €250 gift card is ready to activate. To receive the code, enter your bank card details and pay the activation fee on our page.",
        "ar": "بطاقة الهدايا بقيمة 250 يورو جاهزة للتفعيل. للحصول على الرمز، أدخلوا بيانات بطاقتكم البنكية وادفعوا رسوم التفعيل عبر صفحتنا.",
    },
    "fake_immigration_service": {
        "fr": "Votre demande de visa peut être traitée en priorité si vous effectuez aujourd'hui un virement supplémentaire sur le compte communiqué par notre agent. La place est réservée après paiement.",
        "en": "Your visa application can receive priority processing if you make an additional transfer today to the account provided by our agent. Your place is reserved after payment.",
        "ar": "يمكن معالجة طلب التأشيرة الخاص بكم بالأولوية إذا أجرَيتم اليوم تحويلاً إضافياً إلى الحساب الذي يرسله وكيلنا. يتم حجز المكان بعد الدفع.",
    },
    "fake_job_offer": {
        "fr": "Votre candidature est retenue pour un poste à distance, sans entretien préalable. Pour recevoir votre contrat et commencer lundi, versez les frais d'inscription demandés.",
        "en": "Your application has been accepted for a remote position without a prior interview. To receive your contract and start on Monday, pay the requested registration fee.",
        "ar": "تم قبول ترشيحكم لوظيفة عن بُعد دون إجراء مقابلة مسبقة. للحصول على العقد وبدء العمل يوم الاثنين، ادفعوا رسوم التسجيل المطلوبة.",
    },
    "fake_loan_approval": {
        "fr": "Votre prêt de 8 000 € est déjà approuvé, même si vous n'avez pas déposé de dossier. Transférez les frais de déblocage aujourd'hui pour recevoir les fonds.",
        "en": "Your €8,000 loan has already been approved, even though you did not submit an application. Transfer the release fee today to receive the funds.",
        "ar": "تمت الموافقة مسبقاً على قرضكم بقيمة 8000 يورو رغم أنكم لم تقدموا طلباً. حولوا رسوم صرف القرض اليوم لتلقي الأموال.",
    },
    "fake_mobile_operator": {
        "fr": "Votre numéro sera transféré sur une nouvelle carte SIM dans quelques minutes. Pour empêcher cette opération, communiquez-nous le code de vérification reçu par SMS.",
        "en": "Your number will be transferred to a new SIM card in a few minutes. To stop this operation, send us the verification code you received by text message.",
        "ar": "سيتم نقل رقمكم إلى بطاقة SIM جديدة خلال دقائق. لإيقاف هذه العملية، أرسلوا إلينا رمز التحقق الذي توصلتم به عبر الرسائل النصية.",
    },
    "fake_password_reset": {
        "fr": "Une demande de réinitialisation a été enregistrée alors que vous ne l'avez peut-être pas initiée. Pour annuler cette demande, saisissez votre mot de passe actuel et le code reçu sur le formulaire indiqué.",
        "en": "A password reset request has been recorded, although you may not have initiated it. To cancel the request, enter your current password and the code you received in the form provided.",
        "ar": "تم تسجيل طلب لإعادة تعيين كلمة المرور رغم أنكم ربما لم تطلبوه. لإلغاء الطلب، أدخلوا كلمة المرور الحالية والرمز الذي توصلتم به في الاستمارة المشار إليها.",
    },
    "fake_refund": {
        "fr": "Un remboursement de 184 € vous serait dû. Pour recevoir le virement aujourd'hui, saisissez le numéro de votre carte, sa date d'expiration et le cryptogramme sur le formulaire reçu.",
        "en": "You are reportedly owed a €184 refund. To receive the transfer today, enter your card number, expiry date, and security code in the form you received.",
        "ar": "يُقال إن لكم مبلغاً مسترداً قدره 184 يورو. لتلقي التحويل اليوم، أدخلوا رقم البطاقة وتاريخ انتهائها ورمز الأمان في الاستمارة التي توصلتم بها.",
    },
    "fake_social_account": {
        "fr": "Votre compte a fait l'objet d'un signalement et sera désactivé ce soir. Pour conserver son accès, répondez avec votre mot de passe et le code de connexion reçu par SMS.",
        "en": "Your account has been reported and will be disabled tonight. To keep access, reply with your password and the login code sent to you by text message.",
        "ar": "تم الإبلاغ عن حسابكم وسيتم تعطيله هذا المساء. للاحتفاظ بإمكانية الوصول، أجيبوا بكلمة المرور ورمز تسجيل الدخول الذي توصلتم به عبر الرسائل النصية.",
    },
    "fake_subscription_charge": {
        "fr": "Un abonnement Premium de 79 € sera débité demain sur votre compte. Si vous ne reconnaissez pas cet achat, ouvrez le lien reçu et saisissez les informations de votre carte pour bloquer le prélèvement.",
        "en": "A €79 Premium subscription will be charged to your account tomorrow. If you do not recognize this purchase, open the link you received and enter your card details to block the charge.",
        "ar": "سيتم اقتطاع 79 يورو مقابل اشتراك Premium من حسابكم غداً. إذا كنتم لا تعرفون هذه العملية، افتحوا الرابط الذي توصلتم به وأدخلوا بيانات بطاقتكم لإيقاف الاقتطاع.",
    },
    "fake_prize": {
        "fr": "Félicitations ! Votre numéro de téléphone a été tiré au sort et vous remportez un cadeau de grande valeur. Pour recevoir votre lot, transmettez vos coordonnées et payez les frais de traitement.",
        "en": "Congratulations! Your phone number was selected in a draw and you have won a valuable gift. To receive it, provide your personal details and pay the processing fee.",
        "ar": "تهانينا! تم اختيار رقم هاتفكم في السحب وفزتم بهدية ثمينة. لاستلامها، أرسلوا بياناتكم الشخصية وادفعوا رسوم المعالجة.",
    },
    "fake_tax_refund": {
        "fr": "Un remboursement fiscal de 312 € vous attend, même si vous n'avez effectué aucune demande. Pour recevoir la somme aujourd'hui, renseignez vos coordonnées bancaires sur le formulaire accessible par ce lien.",
        "en": "A €312 tax refund is waiting for you, even though you did not submit a claim. To receive the money today, enter your banking details in the form available through this link.",
        "ar": "ينتظركم استرداد ضريبي بقيمة 312 يورو رغم أنكم لم تقدموا أي طلب. لتلقي المبلغ اليوم، أدخلوا بياناتكم البنكية في الاستمارة المتاحة عبر هذا الرابط.",
    },
    "fake_technical_invoice": {
        "fr": "Votre licence logicielle arrive à expiration aujourd'hui. Pour éviter la fermeture immédiate du compte, payez la facture jointe et saisissez votre clé de licence sur la page de règlement.",
        "en": "Your software license expires today. To avoid immediate account closure, pay the attached invoice and enter your license key on the payment page.",
        "ar": "ستنتهي صلاحية رخصة البرنامج اليوم. لتجنب إغلاق الحساب فوراً، ادفعوا الفاتورة المرفقة وأدخلوا مفتاح الترخيص في صفحة الدفع.",
    },
    "fake_technical_support": {
        "fr": "Une infection a été détectée sur votre ordinateur. Appelez immédiatement le numéro affiché et installez l'outil indiqué afin que notre technicien puisse prendre le contrôle à distance.",
        "en": "An infection has been detected on your computer. Call the displayed number immediately and install the recommended tool so our technician can take remote control.",
        "ar": "تم اكتشاف إصابة في حاسوبكم. اتصلوا فوراً بالرقم الظاهر وثبتوا الأداة المقترحة حتى يتمكن الفني من التحكم في الجهاز عن بُعد.",
    },
}


def main():
    if not SOURCE.exists():
        raise SystemExit(f"ERREUR : fichier source introuvable : {SOURCE}")

    rows = json.loads(SOURCE.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or len(rows) != 90:
        raise SystemExit("ERREUR : V14 doit contenir exactement 90 messages.")

    ids = [r.get("id") for r in rows]
    if len(set(ids)) != 90:
        raise SystemExit("ERREUR : les identifiants V14 ne sont pas uniques.")

    by_family = defaultdict(list)
    for row in rows:
        by_family[row["template_family"]].append(row)

    if len(by_family) != 30:
        raise SystemExit(f"ERREUR : 30 familles attendues, {len(by_family)} trouvées.")

    if set(REVISIONS) - set(by_family):
        raise SystemExit(f"ERREUR : familles absentes : {sorted(set(REVISIONS) - set(by_family))}")

    expected_languages = {"fr", "en", "ar"}
    for family, family_rows in by_family.items():
        if len(family_rows) != 3 or {r["language"] for r in family_rows} != expected_languages:
            raise SystemExit(f"ERREUR : triplet FR/EN/AR invalide pour {family}.")
        if any(r.get("category") != "spam" for r in family_rows):
            raise SystemExit(f"ERREUR : catégorie incorrecte dans {family}.")

    revised = 0
    for row in rows:
        family = row["template_family"]
        if family in REVISIONS:
            row["content"] = REVISIONS[family][row["language"]]
            revised += 1

    if revised != len(REVISIONS) * 3:
        raise SystemExit(f"ERREUR : {revised} contenus modifiés au lieu de {len(REVISIONS) * 3}.")

    OUTPUT.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Relecture du fichier écrit.
    check = json.loads(OUTPUT.read_text(encoding="utf-8"))
    check_ids = [r["id"] for r in check]

    assert len(check) == 90
    assert len(set(check_ids)) == 90
    assert Counter(r["language"] for r in check) == {"fr": 30, "en": 30, "ar": 30}
    assert all(r["category"] == "spam" for r in check)

    print("OK : V15 Spam générée.")
    print("Messages totaux :", len(check))
    print("Messages révisés :", revised)
    print("Familles révisées :", len(REVISIONS))
    print("Messages conservés sans modification :", len(check) - revised)
    print("Langues :", dict(Counter(r["language"] for r in check)))
    print("Identifiants uniques :", len(set(check_ids)))
    print("Fichier créé :", OUTPUT)
    print("V14 est conservée et n'a pas été modifiée.")


if __name__ == "__main__":
    main()
