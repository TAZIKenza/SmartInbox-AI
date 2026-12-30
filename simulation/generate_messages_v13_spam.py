import json
from pathlib import Path

SOURCE = Path("simulation/synthetic_messages_v12_spam.json")
DESTINATION = Path("simulation/synthetic_messages_v13_spam.json")

REVISIONS = {'fake_delivery_fee': {'fr': "Votre colis est en attente de livraison. Pour éviter son retour à l'expéditeur, réglez les frais demandés via le lien de paiement indiqué dans ce message.", 'en': 'Your parcel is awaiting delivery. To prevent it from being returned to the sender, pay the requested fee through the payment link provided in this message.', 'ar': 'طردكم في انتظار التسليم. لتجنب إرجاعه إلى المرسل، ادفعوا الرسوم المطلوبة عبر رابط الدفع الوارد في هذه الرسالة.'}, 'fake_bank_security': {'fr': "ALERTE : l'accès à votre compte bancaire sera suspendu aujourd'hui. Vérifiez immédiatement vos informations personnelles en utilisant le lien reçu dans ce message.", 'en': 'ALERT: access to your bank account will be suspended today. Verify your personal information immediately using the link in this message.', 'ar': 'تحذير: سيتم تعليق الوصول إلى حسابكم البنكي اليوم. تحققوا فوراً من معلوماتكم الشخصية باستخدام الرابط الوارد في هذه الرسالة.'}, 'fake_payment_dispute': {'fr': "Une opération inhabituelle a été signalée sur votre compte. Pour l'annuler, confirmez immédiatement votre numéro de carte et vos données bancaires via le lien indiqué.", 'en': 'An unusual transaction has been reported on your account. To cancel it, immediately confirm your card number and banking details through the link provided.', 'ar': 'تم الإبلاغ عن عملية غير معتادة في حسابكم. لإلغائها، أكدوا فوراً رقم بطاقتكم وبياناتكم البنكية عبر الرابط المذكور.'}, 'fake_mobile_operator': {'fr': "Votre ligne téléphonique sera désactivée aujourd'hui. Pour conserver votre numéro, communiquez le code de vérification reçu à notre prétendu service client.", 'en': 'Your phone line will be deactivated today. To keep your number, send the verification code you received to our supposed customer service team.', 'ar': 'سيتم تعطيل خطكم الهاتفي اليوم. للاحتفاظ برقمكم، أرسلوا رمز التحقق الذي توصلتم به إلى فريق خدمة العملاء المزعوم.'}, 'fake_technical_support': {'fr': 'Une infection grave aurait été détectée sur votre ordinateur. Appelez immédiatement le numéro indiqué pour obtenir une assistance technique et éviter la perte de vos fichiers.', 'en': 'A serious infection has reportedly been detected on your computer. Call the number provided immediately for technical assistance and to avoid losing your files.', 'ar': 'يُزعم أنه تم اكتشاف إصابة خطيرة في حاسوبكم. اتصلوا فوراً بالرقم المذكور للحصول على دعم تقني وتجنب فقدان ملفاتكم.'}, 'fake_inheritance': {'fr': 'Un particulier que vous ne connaissez pas souhaite vous transmettre une importante fortune. Envoyez une copie de vos documents personnels pour ouvrir le dossier.', 'en': 'A person you do not know wishes to transfer a large fortune to you. Send a copy of your personal documents to open the case.', 'ar': 'يرغب شخص لا تعرفونه في تحويل ثروة كبيرة إليكم. أرسلوا نسخة من وثائقكم الشخصية لفتح الملف.'}, 'fake_urgent_invoice': {'fr': "DERNIER RAPPEL : une facture reste impayée. Réglez immédiatement le montant demandé via le lien de paiement indiqué afin d'éviter des poursuites.", 'en': 'FINAL REMINDER: an invoice remains unpaid. Pay the requested amount immediately through the payment link provided to avoid legal action.', 'ar': 'تذكير أخير: لا تزال هناك فاتورة غير مدفوعة. ادفعوا المبلغ المطلوب فوراً عبر رابط الدفع المذكور لتجنب الإجراءات القانونية.'}, 'fake_tax_refund': {'fr': 'Vous pouvez recevoir un remboursement fiscal exceptionnel. Remplissez le formulaire reçu en indiquant vos coordonnées bancaires afin que le montant soit versé.', 'en': 'You may receive an exceptional tax refund. Complete the form you received with your banking details so the amount can be transferred.', 'ar': 'يمكنكم الحصول على استرداد ضريبي استثنائي. املؤوا الاستمارة التي توصلتم بها ببياناتكم البنكية حتى يتم تحويل المبلغ.'}, 'fake_prize_delivery': {'fr': 'Votre cadeau est prêt à être expédié. Payez les frais de traitement demandés via le lien indiqué pour organiser sa livraison.', 'en': 'Your gift is ready to be shipped. Pay the requested processing fee through the link provided to arrange delivery.', 'ar': 'أصبحت هديتكم جاهزة للشحن. ادفعوا رسوم المعالجة المطلوبة عبر الرابط المذكور لترتيب التوصيل.'}, 'fake_celebrity_giveaway': {'fr': 'Un influenceur connu vous aurait sélectionné pour recevoir un cadeau de grande valeur. Payez les frais de livraison demandés pour le récupérer.', 'en': 'A well-known influencer has reportedly selected you to receive a valuable gift. Pay the requested delivery fee to collect it.', 'ar': 'يُقال إن مؤثراً معروفاً اختاركم للحصول على هدية ثمينة. ادفعوا رسوم التوصيل المطلوبة لاستلامها.'}}

with SOURCE.open("r", encoding="utf-8") as f:
    messages = json.load(f)

updated = 0
for message in messages:
    family = message.get("template_family")
    language = message.get("language")
    if family in REVISIONS and language in REVISIONS[family]:
        message["content"] = REVISIONS[family][language]
        updated += 1

if updated != 30:
    raise SystemExit(
        f"ERREUR : 30 messages étaient attendus pour les 10 familles, "
        f"mais {updated} ont été modifiés. Vérifie le fichier source."
    )

DESTINATION.parent.mkdir(parents=True, exist_ok=True)
with DESTINATION.open("w", encoding="utf-8") as f:
    json.dump(messages, f, ensure_ascii=False, indent=2)
    f.write("\\n")

print(f"OK : {updated} messages révisés.")
print(f"Fichier créé : {DESTINATION}")
print("Les 60 autres messages et tous les identifiants/champs ont été conservés.")
