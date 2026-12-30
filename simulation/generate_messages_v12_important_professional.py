
import argparse
import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path


OUTPUT_FILE = Path(
    "simulation/synthetic_messages_v12_important_professional.json"
)

CATEGORY = "important_professional"
LANGUAGES = ("fr", "en", "ar")
SOURCE = "synthetic_v12_important_professional"


# Chaque scénario représente une famille sémantique.
# Les trois textes sont des équivalents conceptuels, pas des copies littérales.
SCENARIOS = [
    (
        "pfe_interview_invitation",
        "Bonjour, après étude de votre candidature pour le stage PFE en Data Science, nous souhaitons vous rencontrer pour un entretien avec l'équipe technique. Seriez-vous disponible jeudi à 10 h ? Merci de nous confirmer votre disponibilité.",
        "Hello, after reviewing your application for the Data Science final-year internship, we would like to invite you to an interview with our technical team. Would you be available on Thursday at 10 a.m.? Please confirm your availability.",
        "مرحباً، بعد دراسة ترشيحكم لتدريب نهاية الدراسة في علم البيانات، نود دعوتكم لإجراء مقابلة مع الفريق التقني. هل يمكنكم الحضور يوم الخميس على الساعة العاشرة صباحاً؟ يرجى تأكيد توفركم."
    ),
    (
        "pfe_application_documents",
        "Bonjour, votre candidature pour le stage PFE a retenu notre attention. Afin de poursuivre son étude, pourriez-vous nous transmettre votre CV actualisé ainsi que vos relevés de notes avant vendredi ?",
        "Hello, your application for the final-year internship has caught our attention. To continue reviewing it, could you send us your updated CV and academic transcripts by Friday?",
        "مرحباً، لفت ترشيحكم لتدريب نهاية الدراسة انتباهنا. لمواصلة دراسة ملفكم، نرجو إرسال سيرتكم الذاتية المحينة وكشوف النقط قبل يوم الجمعة."
    ),
    (
        "recruiter_followup",
        "Bonjour, je reviens vers vous concernant notre échange au sujet du stage en intelligence artificielle. Le responsable du recrutement souhaite connaître vos disponibilités pour la prochaine étape du processus.",
        "Hello, I am following up on our discussion about the artificial intelligence internship. The recruitment manager would like to know your availability for the next stage of the selection process.",
        "مرحباً، أتواصل معكم مجدداً بخصوص حديثنا حول تدريب الذكاء الاصطناعي. يرغب مسؤول التوظيف في معرفة الأوقات التي تناسبكم للمرحلة المقبلة من عملية الانتقاء."
    ),
    (
        "job_interview_rescheduled",
        "Bonjour, en raison d'un changement dans le planning du recruteur, votre entretien prévu mardi est reporté à mercredi à 14 h. Merci de nous confirmer si ce nouvel horaire vous convient.",
        "Hello, due to a change in the recruiter's schedule, your interview planned for Tuesday has been moved to Wednesday at 2 p.m. Please confirm whether the new time works for you.",
        "مرحباً، بسبب تغيير في جدول مسؤول التوظيف، تم تأجيل المقابلة التي كانت مقررة يوم الثلاثاء إلى يوم الأربعاء على الساعة الثانية بعد الزوال. يرجى تأكيد ما إذا كان الموعد الجديد مناسباً لكم."
    ),
    (
        "internship_offer",
        "Bonjour, nous avons le plaisir de vous informer que votre candidature est retenue pour le stage PFE au sein de notre département Data. Merci de nous confirmer votre acceptation avant le 20 janvier afin de préparer les formalités.",
        "Hello, we are pleased to inform you that you have been selected for the final-year internship in our Data department. Please confirm your acceptance by January 20 so that we can prepare the required paperwork.",
        "مرحباً، يسعدنا إبلاغكم بأنه تم اختياركم لإجراء تدريب نهاية الدراسة داخل قسم البيانات لدينا. نرجو تأكيد قبولكم قبل 20 يناير حتى نتمكن من إعداد الإجراءات الإدارية اللازمة."
    ),
    (
        "internship_convention_request",
        "Bonjour, pour finaliser votre dossier de stage, nous avons besoin de votre convention de stage signée par votre établissement. Merci de nous transmettre le document avant le début de votre période en entreprise.",
        "Hello, to complete your internship file, we need the internship agreement signed by your university. Please send us the document before your placement begins.",
        "مرحباً، لاستكمال ملف تدريبكم، نحتاج إلى اتفاقية التدريب موقعة من طرف مؤسستكم التعليمية. يرجى إرسال الوثيقة قبل بداية فترة التدريب داخل الشركة."
    ),
    (
    "cv_requested",
    "Bonjour, à la suite de notre premier entretien, notre équipe technique souhaiterait approfondir l'évaluation de votre profil. Pourriez-vous nous transmettre un portfolio présentant vos projets techniques, notamment vos dépôts GitHub, vos réalisations en Python et vos expériences en Machine Learning ?",
    "Hello, following our initial interview, our technical team would like to assess your profile in more detail. Could you share a portfolio showcasing your technical projects, particularly your GitHub repositories, Python work, and machine learning experience?",
    "مرحباً، بعد المقابلة الأولى، يرغب فريقنا التقني في تقييم مهاراتكم بشكل أعمق. هل يمكنكم إرسال ملف أعمال يتضمن مشاريعكم التقنية، وخاصة مستودعاتكم على GitHub وإنجازاتكم في بايثون وتجاربكم في التعلم الآلي؟"
    ),
    (
        "professor_project_feedback",
        "Bonjour, j'ai consulté la dernière version de votre rapport de projet. La partie méthodologie doit être approfondie et les résultats mieux justifiés. Merci de m'envoyer une version corrigée avant notre prochaine séance.",
        "Hello, I have reviewed the latest version of your project report. The methodology section needs more detail, and the results require stronger justification. Please send me a revised version before our next session.",
        "مرحباً، اطلعت على النسخة الأخيرة من تقرير مشروعكم. يجب تعميق جزء المنهجية وتقديم تبريرات أوضح للنتائج. يرجى إرسال نسخة مصححة قبل حصتنا المقبلة."
    ),
    (
        "professor_assignment_deadline",
        "Bonjour, je vous rappelle que le travail demandé dans le cadre du module d'intelligence artificielle doit être remis au plus tard le 18 décembre. Le dépôt devra contenir le rapport ainsi que le code source du projet.",
        "Hello, this is a reminder that the assignment for the Artificial Intelligence module must be submitted by December 18 at the latest. Your submission must include both the report and the project's source code.",
        "مرحباً، أذكركم بأن العمل المطلوب في إطار مادة الذكاء الاصطناعي يجب تسليمه في موعد أقصاه 18 دجنبر. يجب أن يتضمن التسليم التقرير والشفرة المصدرية للمشروع."
    ),
    (
        "thesis_supervision_meeting",
        "Bonjour, je vous propose de faire le point sur l'avancement de votre PFE vendredi à 11 h. Nous examinerons les résultats obtenus, les difficultés rencontrées et les prochaines tâches à réaliser. Merci de préparer votre état d'avancement.",
        "Hello, I suggest reviewing your final-year project progress on Friday at 11 a.m. We will discuss your results, current challenges, and the next tasks. Please prepare a progress update for the meeting.",
        "مرحباً، أقترح عقد اجتماع لمتابعة تقدم مشروع نهاية الدراسة يوم الجمعة على الساعة الحادية عشرة صباحاً. سنناقش النتائج المحققة والصعوبات والمهام المقبلة. يرجى إعداد عرض موجز حول تقدم العمل."
    ),
    (
        "exam_convocation",
        "Bonjour, vous êtes convoqué à l'examen de rattrapage du module Bases de données, prévu le lundi 22 décembre à 9 h en salle B12. Votre présence est obligatoire. Merci de vous présenter muni de votre carte d'étudiant.",
        "Hello, you are required to attend the Database Systems resit examination on Monday, December 22 at 9 a.m. in room B12. Attendance is mandatory. Please bring your student ID.",
        "مرحباً، أنتم مدعوون لاجتياز امتحان الاستدراك في مادة قواعد البيانات يوم الاثنين 22 دجنبر على الساعة التاسعة صباحاً بالقاعة B12. الحضور إلزامي، ويرجى إحضار بطاقة الطالب."
    ),
    (
        "exam_schedule_changed",
        "Bonjour, en raison d'une modification du calendrier des examens, l'épreuve de Machine Learning est déplacée au mercredi 24 décembre à 13 h. Merci de prendre en compte ce nouvel horaire et d'en informer les étudiants concernés.",
        "Hello, due to a change in the examination timetable, the Machine Learning exam has been rescheduled to Wednesday, December 24 at 1 p.m. Please take note of the new time and inform the other students concerned.",
        "مرحباً، بسبب تعديل جدول الامتحانات، تم تغيير موعد امتحان التعلم الآلي إلى يوم الأربعاء 24 دجنبر على الساعة الواحدة بعد الزوال. يرجى أخذ الموعد الجديد بعين الاعتبار وإخبار الطلبة المعنيين."
    ),
    (
        "exam_result_review",
        "Bonjour, après consultation de votre demande concernant la note de l'examen, je vous propose un rendez-vous jeudi à 12 h pour examiner votre copie et vous expliquer les éléments de correction.",
        "Hello, following your request about your examination grade, I would like to arrange a meeting on Thursday at noon to review your paper and explain the marking.",
        "مرحباً، بعد الاطلاع على طلبكم بخصوص نقطة الامتحان، أقترح تحديد موعد يوم الخميس على الساعة الثانية عشرة لمراجعة ورقة إجابتكم وشرح عناصر التصحيح."
    ),
    (
        "course_registration_issue",
        "Bonjour, votre inscription au module Projet de fin d'études n'apparaît pas encore dans le système. Merci de passer au service de scolarité avec votre justificatif d'inscription afin de régulariser votre situation avant la clôture des inscriptions.",
        "Hello, your registration for the Final-Year Project module is not yet visible in the system. Please visit the academic office with your registration confirmation to resolve this before registration closes.",
        "مرحباً، لم يظهر تسجيلكم في مادة مشروع نهاية الدراسة في النظام بعد. يرجى التوجه إلى مصلحة شؤون الطلبة مع وثيقة إثبات التسجيل لتسوية وضعيتكم قبل إغلاق التسجيلات."
    ),
    (
        "academic_absence_justification",
        "Bonjour, votre absence à la séance de travaux pratiques du 10 décembre doit être justifiée auprès de l'administration pédagogique. Merci de déposer votre justificatif au bureau de scolarité dans le délai prévu par le règlement.",
        "Hello, your absence from the practical session on December 10 must be justified with the academic administration. Please submit your supporting document to the student office within the deadline specified in the regulations.",
        "مرحباً، يجب تبرير غيابكم عن حصة الأعمال التطبيقية يوم 10 دجنبر لدى الإدارة التربوية. يرجى إيداع الوثيقة التبريرية بمصلحة شؤون الطلبة داخل الأجل المحدد في النظام الداخلي."
    ),
    (
        "administrative_certificate_request",
        "Bonjour, afin de compléter votre dossier de candidature, nous vous prions de fournir une attestation de scolarité pour l'année universitaire en cours. Merci de déposer le document original au service administratif avant jeudi.",
        "Hello, to complete your application file, please provide a certificate of enrollment for the current academic year. Submit the original document to the administrative office before Thursday.",
        "مرحباً، لاستكمال ملف ترشيحكم، نرجو منكم تقديم شهادة مدرسية للسنة الجامعية الحالية. يرجى إيداع الوثيقة الأصلية لدى المصلحة الإدارية قبل يوم الخميس."
    ),
    (
        "administrative_document_missing",
        "Bonjour, après vérification de votre dossier, nous constatons que la copie de votre CIN manque encore. Merci de transmettre ce document au service administratif afin que votre dossier puisse être traité.",
        "Hello, after reviewing your file, we noticed that a copy of your national ID is still missing. Please send this document to the administrative office so that your application can be processed.",
        "مرحباً، بعد مراجعة ملفكم، تبين أن نسخة بطاقة التعريف الوطنية لا تزال ناقصة. يرجى إرسال هذه الوثيقة إلى المصلحة الإدارية حتى يتسنى معالجة ملفكم."
    ),
    (
        "student_file_validation",
        "Bonjour, votre dossier de réinscription a été examiné. Certaines informations doivent être corrigées, notamment votre adresse et votre numéro de téléphone. Merci de mettre à jour ces éléments et de retourner le formulaire signé.",
        "Hello, your re-enrollment file has been reviewed. Some details need correction, particularly your address and phone number. Please update this information and return the signed form.",
        "مرحباً، تمت مراجعة ملف إعادة تسجيلكم. يجب تصحيح بعض المعلومات، خاصة عنوانكم ورقم هاتفكم. يرجى تحديث هذه البيانات وإعادة إرسال الاستمارة موقعة."
    ),
    (
        "scholarship_application_deadline",
        "Bonjour, la date limite de dépôt des dossiers de demande de bourse approche. Les étudiants souhaitant présenter une candidature doivent transmettre le formulaire complété ainsi que les pièces justificatives avant le 15 janvier.",
        "Hello, the deadline for scholarship applications is approaching. Students wishing to apply must submit the completed form and supporting documents by January 15.",
        "مرحباً، اقترب آخر أجل لإيداع ملفات طلب المنحة. يتعين على الطلبة الراغبين في الترشح إرسال الاستمارة المعبأة والوثائق المطلوبة قبل 15 يناير."
    ),
    (
        "tuition_payment_regularization",
        "Bonjour, notre service comptable constate qu'une partie des frais de scolarité reste à régulariser sur votre dossier. Merci de contacter le service financier avant la date limite afin d'éviter le blocage de votre inscription aux examens.",
        "Hello, our finance department has identified an outstanding balance on your tuition account. Please contact the finance office before the deadline to avoid restrictions on your examination registration.",
        "مرحباً، لاحظت مصلحة المحاسبة أن جزءاً من رسوم الدراسة لا يزال غير مؤدى في ملفكم. يرجى التواصل مع المصلحة المالية قبل الموعد النهائي لتفادي تعطيل تسجيلكم للامتحانات."
    ),
    (
        "project_meeting_invitation",
        "Bonjour à tous, une réunion de suivi du projet est prévue mardi à 15 h dans la salle de conférence. Nous devons valider les choix techniques et répartir les tâches de la prochaine itération. Merci de préparer vos points d'avancement.",
        "Hello everyone, a project review meeting is scheduled for Tuesday at 3 p.m. in the conference room. We need to approve the technical decisions and assign tasks for the next iteration. Please prepare your progress updates.",
        "مرحباً بالجميع، سيُعقد اجتماع لمتابعة المشروع يوم الثلاثاء على الساعة الثالثة بعد الزوال بقاعة الاجتماعات. علينا المصادقة على الاختيارات التقنية وتوزيع مهام المرحلة المقبلة. يرجى إعداد نقاط تقدم العمل."
    ),
    (
        "project_deliverable_deadline",
        "Bonjour, la livraison de la nouvelle version de l'application est attendue au plus tard le 19 décembre. Elle doit inclure les fonctionnalités validées, les tests associés et la documentation technique. Merci de signaler immédiatement tout risque de retard.",
        "Hello, the new version of the application must be delivered by December 19 at the latest. It should include the approved features, related tests, and technical documentation. Please report any risk of delay immediately.",
        "مرحباً، يجب تسليم النسخة الجديدة من التطبيق في موعد أقصاه 19 دجنبر. ينبغي أن تتضمن الوظائف التي تمت المصادقة عليها والاختبارات المرتبطة بها والوثائق التقنية. يرجى الإبلاغ فوراً عن أي احتمال للتأخير."
    ),
    (
        "client_requirements_review",
        "Bonjour, le client a transmis des précisions concernant les fonctionnalités attendues pour le tableau de bord. Merci d'examiner le document joint et de nous communiquer les éventuelles incohérences avant la réunion de validation.",
        "Hello, the client has provided further details about the expected dashboard features. Please review the attached document and report any inconsistencies before the validation meeting.",
        "مرحباً، أرسل العميل توضيحات إضافية بشأن الوظائف المطلوبة في لوحة القيادة. يرجى مراجعة الوثيقة المرفقة وإبلاغنا بأي نقاط غير متناسقة قبل اجتماع المصادقة."
    ),
    (
    "technical_report_feedback",
    "Bonjour, après la revue du livrable de l'API, plusieurs éléments doivent être améliorés avant sa mise en production. Merci de préciser les choix d'architecture, de joindre les résultats des tests de performance et de compléter la documentation des endpoints concernés. Nous avons besoin de cette version corrigée pour la prochaine revue technique.",
    "Hello, following the review of the API deliverable, several aspects need improvement before production deployment. Please clarify the architecture decisions, include the performance test results, and complete the documentation for the relevant endpoints. We need the revised version for the next technical review.",
    "مرحباً، بعد مراجعة المخرج التقني الخاص بواجهة API، تبيّن أن هناك عدة نقاط يجب تحسينها قبل وضعها في بيئة الإنتاج. يرجى توضيح اختيارات البنية التقنية، وإرفاق نتائج اختبارات الأداء، واستكمال توثيق نقاط النهاية المعنية. نحتاج إلى النسخة المصححة قبل المراجعة التقنية القادمة."
    ),
    (
        "team_task_assignment",
        "Bonjour, dans le cadre de la prochaine phase du projet, tu prendras en charge l'intégration de l'API et la rédaction des tests unitaires. Merci de consulter les spécifications partagées et de nous proposer un planning avant la fin de journée.",
        "Hello, for the next project phase, you will be responsible for integrating the API and writing the unit tests. Please review the shared specifications and send us a proposed schedule by the end of the day.",
        "مرحباً، في إطار المرحلة المقبلة من المشروع، ستتولون مسؤولية دمج واجهة API وكتابة اختبارات الوحدات. يرجى الاطلاع على المواصفات المشتركة واقتراح جدول زمني قبل نهاية اليوم."
    ),
    (
        "work_schedule_change",
        "Bonjour, l'organisation de l'équipe évolue à partir de la semaine prochaine. Votre journée de présence au bureau passe du mercredi au jeudi. Merci de confirmer la bonne prise en compte de ce changement dans votre planning.",
        "Hello, the team's working arrangements will change starting next week. Your office day is moving from Wednesday to Thursday. Please confirm that this change has been reflected in your schedule.",
        "مرحباً، سيطرأ تغيير على تنظيم عمل الفريق ابتداءً من الأسبوع المقبل. سينتقل يوم حضوركم إلى المكتب من الأربعاء إلى الخميس. يرجى تأكيد أخذ هذا التغيير بعين الاعتبار في جدولكم."
    ),
    (
        "performance_review_meeting",
        "Bonjour, votre entretien annuel d'évaluation est fixé au 8 janvier à 10 h avec votre responsable. Nous ferons le bilan de vos objectifs, de vos réalisations et des besoins de formation pour l'année à venir.",
        "Hello, your annual performance review is scheduled for January 8 at 10 a.m. with your manager. We will discuss your objectives, achievements, and training needs for the coming year.",
        "مرحباً، تم تحديد موعد مقابلة تقييم الأداء السنوي يوم 8 يناير على الساعة العاشرة صباحاً مع مسؤولكم. سنناقش أهدافكم وإنجازاتكم واحتياجاتكم للتكوين خلال السنة المقبلة."
    ),
    (
        "contract_signature_request",
        "Bonjour, votre contrat de stage est prêt. Merci de vérifier les informations personnelles et les dates indiquées, puis de signer les deux exemplaires et de les retourner au service des ressources humaines avant le démarrage du stage.",
        "Hello, your internship agreement is ready. Please check your personal details and the dates, sign both copies, and return them to Human Resources before your internship begins.",
        "مرحباً، أصبح عقد تدريبكم جاهزاً. يرجى التحقق من المعلومات الشخصية والتواريخ الواردة فيه، ثم توقيع النسختين وإعادتهما إلى مصلحة الموارد البشرية قبل بداية التدريب."
    ),
    (
        "business_trip_approval",
        "Bonjour, votre demande de déplacement à Rabat pour la réunion avec le partenaire a été approuvée. Merci de contacter l'assistante administrative pour organiser le transport et l'hébergement, puis de conserver les justificatifs de dépenses.",
        "Hello, your request to travel to Rabat for the partner meeting has been approved. Please contact the administrative assistant to arrange transportation and accommodation, and keep all expense receipts.",
        "مرحباً، تمت الموافقة على طلب تنقلكم إلى الرباط لحضور الاجتماع مع الشريك. يرجى التواصل مع المساعدة الإدارية لتنظيم النقل والإقامة، مع الاحتفاظ بجميع وثائق المصاريف."
    ),
    (
    "policy_change_acknowledgement",
    "Bonjour, à la suite de la mise à jour de la politique de sécurité informatique, chaque collaborateur doit suivre le nouveau module de sensibilisation et confirmer sa lecture des règles avant le 20 janvier. Cette validation est obligatoire pour le renouvellement de vos accès aux outils internes. Merci de réaliser cette démarche dans le délai indiqué.",
    "Hello, following the update to the company's IT security policy, every employee must complete the new awareness module and acknowledge the updated rules by January 20. This confirmation is required to renew your access to internal tools. Please complete this action before the deadline.",
    "مرحباً، بعد تحديث سياسة أمن المعلومات في الشركة، يتعين على كل موظف إتمام وحدة التوعية الجديدة وتأكيد اطلاعه على القواعد المحدّثة قبل 20 يناير. يُعد هذا التأكيد شرطاً لتجديد صلاحيات الولوج إلى الأدوات الداخلية. يرجى إتمام هذا الإجراء داخل الأجل المحدد."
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
                "id": f"v12_important_professional_{family}_{language}",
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
    expected_families = {scenario[0] for scenario in SCENARIOS}
    ids = [row["id"] for row in rows]
    normalized_contents = [normalize_text(row["content"]) for row in rows]

    assert len(SCENARIOS) == 30, (
        f"30 scénarios attendus, trouvé : {len(SCENARIOS)}"
    )
    assert len(expected_families) == 30, "Noms de familles en double."
    assert len(rows) == 90, f"90 messages attendus, trouvé : {len(rows)}"
    assert len(ids) == len(set(ids)), "Identifiants dupliqués."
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
        assert not missing, f"Champs manquants : {missing}"
        assert row["content"].strip(), f"Message vide : {row['id']}"
        assert row["category"] == CATEGORY
        assert row["language"] in LANGUAGES
        assert row["source"] == SOURCE
        assert row["template_family"] == row["template_group"]
        assert row["urgency"] is None
        assert row["sentiment"] is None

    language_counts = Counter(row["language"] for row in rows)
    assert language_counts == {"fr": 30, "en": 30, "ar": 30}, (
        f"Répartition linguistique incorrecte : {language_counts}"
    )

    families = defaultdict(list)
    for row in rows:
        families[row["template_family"]].append(row)

    assert set(families) == expected_families

    for family, family_rows in families.items():
        family_languages = [row["language"] for row in family_rows]
        assert len(family_rows) == 3, (
            f"{family} : 3 traductions attendues, trouvé {len(family_rows)}"
        )
        assert set(family_languages) == set(LANGUAGES), (
            f"{family} : traductions manquantes ou répétées."
        )

    print("\n=== AUDIT STRUCTUREL V12 IMPORTANT_PROFESSIONAL ===")
    print(f"Messages : {len(rows)}")
    print(f"Scénarios : {len(expected_families)}")
    print(f"Langues : {dict(language_counts)}")
    print(f"Catégories : {dict(Counter(r['category'] for r in rows))}")
    print(f"Familles : {len(families)}")
    print("Doublons exacts/normalisés : 0")
    print("Identifiants uniques : OK")
    print("Champs obligatoires : OK")
    print("3 traductions par famille : OK")
    print("Urgency/sentiment : non annotés")
    print("Audit structurel : OK")


def main():
    parser = argparse.ArgumentParser(
        description="Générer le dataset V12 important_professional."
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rows = generate_rows(args.seed)
    audit(rows)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(rows, file, ensure_ascii=False, indent=2)

    print(f"\nFichier créé : {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
