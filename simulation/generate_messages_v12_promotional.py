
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
CATEGORY = "promotional"
SOURCE = "synthetic_v12_promotional"

OUTPUT_PATH = Path(__file__).with_name(
    "synthetic_messages_v12_promotional.json"
)


# ============================================================
# SCENARIOS
# 30 scénarios x 3 langues = 90 messages
# Chaque scénario représente une communication marketing.
# ============================================================

SCENARIOS = [

    (
        "seasonal_sale",
        "Profitez de notre grande promotion de saison : jusqu'à 40 % de réduction sur une sélection d'articles. Découvrez les offres sur notre boutique.",
        "Enjoy our seasonal sale: get up to 40% off selected items. Discover the offers in our store.",
        "استفيدوا من تخفيضات موسمنا: خصومات تصل إلى 40٪ على مجموعة مختارة من المنتجات. اكتشفوا العروض في متجرنا."
    ),

    (
        "flash_sale",
        "Vente flash ! Bénéficiez de 30 % de réduction sur une sélection de produits pendant notre opération spéciale. Découvrez les articles concernés.",
        "Flash sale! Get 30% off selected products during our special promotion. Explore the eligible items.",
        "تخفيضات سريعة! استفيدوا من خصم بنسبة 30٪ على منتجات مختارة خلال عرضنا الخاص. اكتشفوا المنتجات المعنية."
    ),

    (
        "welcome_discount",
        "Bienvenue dans notre boutique ! Pour votre première commande, profitez de 15 % de réduction avec le code BIENVENUE15.",
        "Welcome to our store! Get 15% off your first order with the code WELCOME15.",
        "مرحباً بكم في متجرنا! استفيدوا من خصم بنسبة 15٪ على طلبكم الأول باستعمال الرمز WELCOME15."
    ),

    (
        "free_shipping",
        "Bonne nouvelle : la livraison est offerte sur toutes les commandes dépassant 300 DH pendant notre opération promotionnelle.",
        "Good news: enjoy free delivery on all orders over 300 MAD during our promotional campaign.",
        "خبر سار: استفيدوا من التوصيل المجاني لجميع الطلبات التي تتجاوز 300 درهم خلال حملتنا الترويجية."
    ),

    (
        "bundle_offer",
        "Découvrez notre offre spéciale : achetez deux articles de la collection sélectionnée et bénéficiez de 20 % de réduction sur le troisième.",
        "Discover our special offer: buy two items from the selected collection and get 20% off the third.",
        "اكتشفوا عرضنا الخاص: اشتروا قطعتين من المجموعة المختارة واستفيدوا من خصم بنسبة 20٪ على القطعة الثالثة."
    ),

    (
        "loyalty_points",
        "Cette semaine, vos achats vous rapportent le double de points dans notre programme fidélité. Profitez de cette offre dans nos magasins participants.",
        "This week, your purchases earn double points in our loyalty program. Enjoy this offer at participating stores.",
        "هذا الأسبوع، ستحصلون على ضعف نقاط الولاء مقابل مشترياتكم. استفيدوا من هذا العرض في المتاجر المشاركة."
    ),

    (
        "birthday_offer",
        "Pour célébrer votre anniversaire, notre boutique vous offre un bon de réduction de 20 % valable sur votre prochain achat.",
        "To celebrate your birthday, our store is offering you a 20% discount voucher for your next purchase.",
        "بمناسبة عيد ميلادكم، يقدم لكم متجرنا قسيمة تخفيض بنسبة 20٪ صالحة على عملية الشراء القادمة."
    ),

    (
        "new_collection",
        "Notre nouvelle collection est arrivée ! Découvrez les dernières pièces et profitez d'une remise de lancement de 10 % cette semaine.",
        "Our new collection has arrived! Explore the latest items and enjoy a 10% launch discount this week.",
        "وصلت مجموعتنا الجديدة! اكتشفوا أحدث المنتجات واستفيدوا من تخفيض الإطلاق بنسبة 10٪ خلال هذا الأسبوع."
    ),

    (
        "product_launch",
        "Découvrez notre nouveau modèle, désormais disponible en boutique. Pour son lancement, profitez d'un prix spécial pendant les premiers jours.",
        "Discover our new model, now available in store. Enjoy a special launch price for the first few days.",
        "اكتشفوا طرازنا الجديد المتوفر الآن في المتجر. استفيدوا من سعر خاص بمناسبة إطلاقه خلال الأيام الأولى."
    ),

    (
        "premium_trial",
        "Découvrez notre formule Premium gratuitement pendant 30 jours. Accédez à davantage de fonctionnalités et choisissez ensuite votre abonnement.",
        "Try our Premium plan free for 30 days. Access more features and choose your subscription afterward.",
        "اكتشفوا باقة Premium مجاناً لمدة 30 يوماً. استفيدوا من المزيد من الميزات ثم اختاروا الاشتراك المناسب لكم."
    ),

    (
        "restaurant_offer",
        "Offre spéciale dans nos restaurants : profitez d'un menu complet à prix réduit du lundi au jeudi. Consultez les restaurants participants.",
        "Special offer at our restaurants: enjoy a complete meal at a reduced price from Monday to Thursday. Check participating locations.",
        "عرض خاص في مطاعمنا: استمتعوا بوجبة كاملة بسعر مخفض من الاثنين إلى الخميس. اكتشفوا المطاعم المشاركة."
    ),

    (
        "referral_discount",
        "Invitez vos proches à découvrir notre boutique ! Vous recevrez un bon de réduction après leur premier achat effectué avec votre lien de parrainage.",
        "Invite friends and family to discover our store! You will receive a discount voucher after their first purchase using your referral link.",
        "ادعوا أصدقاءكم وأفراد عائلتكم لاكتشاف متجرنا! ستحصلون على قسيمة تخفيض بعد إتمامهم أول عملية شراء باستعمال رابط الدعوة الخاص بكم."
    ),

    (
        "clearance_sale",
        "Dernière démarque ! Retrouvez une sélection d'articles à prix réduits dans notre espace déstockage, dans la limite des stocks disponibles.",
        "Final clearance! Find selected items at reduced prices in our clearance section, while stocks last.",
        "التخفيضات النهائية! اكتشفوا مجموعة من المنتجات بأسعار منخفضة في قسم تصفية المخزون، حسب الكمية المتوفرة."
    ),

    (
        "student_discount",
        "Profitez de notre offre spéciale étudiants : présentez votre justificatif étudiant et bénéficiez de 15 % de réduction sur une sélection de produits.",
        "Enjoy our special student offer: show your student ID and get 15% off selected products.",
        "استفيدوا من عرضنا الخاص بالطلبة: قدموا بطاقة الطالب واحصلوا على خصم بنسبة 15٪ على مجموعة مختارة من المنتجات."
    ),

    (
        "weekend_offer",
        "Le week-end approche ! Profitez de 25 % de réduction sur une sélection d'articles dans notre boutique en ligne jusqu'à dimanche soir.",
        "The weekend is coming! Enjoy 25% off selected items in our online store until Sunday evening.",
        "اقتربت عطلة نهاية الأسبوع! استفيدوا من خصم بنسبة 25٪ على مجموعة مختارة من المنتجات في متجرنا الإلكتروني إلى غاية مساء الأحد."
    ),

    (
        "holiday_gift_guide",
        "Préparez vos cadeaux de fête avec notre sélection spéciale. Découvrez nos idées cadeaux et profitez de réductions sur plusieurs articles.",
        "Get ready for the holidays with our special gift selection. Explore gift ideas and enjoy discounts on selected items.",
        "استعدوا للأعياد مع مجموعتنا الخاصة من الهدايا. اكتشفوا أفكاراً متنوعة واستفيدوا من تخفيضات على منتجات مختارة."
    ),

    (
        "subscription_discount",
        "Abonnez-vous à notre formule annuelle cette semaine et bénéficiez de 20 % de réduction sur le prix de l'abonnement.",
        "Subscribe to our annual plan this week and get 20% off the subscription price.",
        "اشتركوا في باقتنا السنوية خلال هذا الأسبوع واستفيدوا من خصم بنسبة 20٪ على سعر الاشتراك."
    ),

    (
        "cashback_offer",
        "Pour chaque achat supérieur à 500 DH, recevez 50 DH en crédit promotionnel à utiliser lors de votre prochaine commande.",
        "For every purchase over 500 MAD, receive 50 MAD in promotional credit to use on your next order.",
        "مقابل كل عملية شراء تتجاوز 500 درهم، احصلوا على رصيد ترويجي بقيمة 50 درهماً لاستعماله في طلبكم القادم."
    ),

    (
        "limited_edition",
        "Notre édition limitée est disponible ! Découvrez cette collection exclusive proposée en quantité limitée sur notre boutique en ligne.",
        "Our limited edition is here! Discover this exclusive collection, available in limited quantities in our online store.",
        "إصدارنا المحدود أصبح متوفراً! اكتشفوا هذه المجموعة الحصرية المعروضة بكميات محدودة في متجرنا الإلكتروني."
    ),

    (
        "buy_more_save_more",
        "Plus vous achetez, plus vous économisez ! Bénéficiez de réductions progressives selon le nombre d'articles sélectionnés dans votre panier.",
        "The more you buy, the more you save! Get increasing discounts based on the number of selected items in your cart.",
        "كلما اشتريتم أكثر، وفرتم أكثر! استفيدوا من تخفيضات متزايدة حسب عدد المنتجات المختارة في سلة التسوق."
    ),

    (
        "beauty_campaign",
        "Découvrez notre sélection beauté : profitez de 20 % de réduction sur les soins et produits cosmétiques participants pendant notre campagne.",
        "Discover our beauty selection: enjoy 20% off participating skincare and cosmetic products during our campaign.",
        "اكتشفوا مجموعتنا الخاصة بالجمال: استفيدوا من خصم بنسبة 20٪ على منتجات العناية بالبشرة والتجميل المشاركة في حملتنا."
    ),

    (
        "electronics_campaign",
        "C'est le moment de renouveler vos équipements ! Profitez de prix promotionnels sur une sélection de smartphones et d'accessoires.",
        "It's time to upgrade your devices! Enjoy promotional prices on selected smartphones and accessories.",
        "حان وقت تجديد أجهزتكم! استفيدوا من أسعار ترويجية على مجموعة مختارة من الهواتف الذكية والإكسسوارات."
    ),

    (
        "travel_campaign",
        "Envie de voyager ? Découvrez notre campagne spéciale avec des tarifs réduits sur une sélection de séjours et de destinations.",
        "Thinking about traveling? Explore our special campaign with reduced prices on selected trips and destinations.",
        "هل ترغبون في السفر؟ اكتشفوا حملتنا الخاصة التي تقدم أسعاراً مخفضة على مجموعة مختارة من الرحلات والوجهات."
    ),

    (
        "food_delivery_coupon",
        "Votre prochaine commande vous attend ! Utilisez le code MIAM20 pour bénéficier de 20 DH de réduction sur votre commande de repas.",
        "Your next order is waiting! Use the code TASTY20 to get 20 MAD off your food order.",
        "طلبكم القادم في انتظاركم! استعملوا الرمز MIAM20 للاستفادة من تخفيض بقيمة 20 درهماً على طلب الطعام."
    ),

    (
        "fashion_campaign",
        "La mode à prix doux : découvrez notre campagne sur les vêtements et accessoires avec jusqu'à 35 % de réduction sur une sélection.",
        "Fashion at great prices: explore our clothing and accessories campaign with up to 35% off selected items.",
        "الأناقة بأسعار مناسبة: اكتشفوا حملتنا الخاصة بالملابس والإكسسوارات مع تخفيضات تصل إلى 35٪ على منتجات مختارة."
    ),

    (
        "sports_campaign",
        "Préparez vos prochaines activités sportives avec notre sélection d'équipements. Profitez de remises spéciales sur plusieurs articles.",
        "Get ready for your next sports activities with our equipment selection. Enjoy special discounts on selected items.",
        "استعدوا لأنشطتكم الرياضية القادمة مع مجموعتنا من المعدات. استفيدوا من تخفيضات خاصة على منتجات مختارة."
    ),

    (
        "home_decor_campaign",
        "Envie de renouveler votre intérieur ? Découvrez notre collection décoration et profitez de prix spéciaux sur une sélection d'articles.",
        "Want to refresh your home? Explore our home decor collection and enjoy special prices on selected items.",
        "هل ترغبون في تجديد ديكور منزلكم؟ اكتشفوا مجموعتنا الخاصة بالديكور واستفيدوا من أسعار مميزة على منتجات مختارة."
    ),

    (
        "early_access_sale",
        "Accédez en avant-première à notre prochaine vente privée et découvrez les offres promotionnelles avant leur ouverture au grand public.",
        "Get early access to our upcoming private sale and discover promotional offers before they open to the public.",
        "احصلوا على فرصة الدخول المبكر إلى تخفيضاتنا الخاصة واكتشفوا العروض الترويجية قبل فتحها للجمهور."
    ),

    (
        "abandoned_cart_offer",
        "Vos articles sélectionnés vous attendent encore ! Finalisez votre commande et profitez de 10 % de réduction avec le code PANIER10.",
        "Your selected items are still waiting for you! Complete your order and get 10% off with the code CART10.",
        "المنتجات التي اخترتموها ما زالت في انتظاركم! أكملوا طلبكم واستفيدوا من خصم بنسبة 10٪ باستعمال الرمز PANIER10."
    ),

    (
        "membership_upgrade",
        "Passez à notre formule Gold et profitez d'avantages exclusifs, de réductions supplémentaires et d'offres réservées à nos membres.",
        "Upgrade to our Gold plan and enjoy exclusive benefits, extra discounts, and offers reserved for our members.",
        "انتقلوا إلى باقة Gold واستفيدوا من مزايا حصرية وتخفيضات إضافية وعروض مخصصة لأعضائنا."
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
                "id": f"v12_promotional_{family}_{language}",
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
        errors.append(f"Nombre de messages incorrect : {len(rows)} au lieu de 90")

    if len(scenario_names) != 30:
        errors.append(
            f"Nombre de scénarios incorrect : {len(scenario_names)} au lieu de 30"
        )

    # Vérification des champs obligatoires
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

    # Vérification des identifiants
    ids = [row.get("id") for row in rows]

    if len(ids) != len(set(ids)):
        errors.append("Identifiants dupliqués")

    # Vérification des catégories, langues et sources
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

        if not isinstance(row.get("content"), str) or not row["content"].strip():
            errors.append(
                f"{row.get('id')}: contenu vide ou invalide"
            )

    # Vérification des familles
    family_languages = defaultdict(list)

    for row in rows:
        family_languages[row.get("template_family")].append(
            row.get("language")
        )

    actual_families = set(family_languages)

    if actual_families != expected_families:
        missing_families = expected_families - actual_families
        unexpected_families = actual_families - expected_families

        errors.append(
            f"Familles incorrectes. Manquantes : {sorted(missing_families)} ; "
            f"inattendues : {sorted(unexpected_families)}"
        )

    for family, languages in family_languages.items():
        if Counter(languages) != Counter(LANGUAGES):
            errors.append(
                f"{family}: langues incorrectes {Counter(languages)}"
            )

    # Vérification des traductions exactes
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

    # Vérification des doublons exacts et normalisés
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
        print("\n=== ERREURS D'AUDIT V12 PROMOTIONAL ===")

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

    print("\n=== AUDIT STRUCTUREL V12 PROMOTIONAL ===")
    print(f"Messages : {len(rows)}")
    print(f"Scénarios : {len(SCENARIOS)}")
    print(f"Langues : {dict(Counter(row['language'] for row in rows))}")
    print(f"Catégories : {dict(Counter(row['category'] for row in rows))}")
    print(f"Familles : {len(set(row['template_family'] for row in rows))}")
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
