"""LangChain + Gemini AI Assistant grounded in the Kyrgyzstan Solution Center database."""
import json
import re
from typing import List, Optional

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Solution
from app.schemas import AssistantRequestIn, AssistantResponseOut, SolutionOut


DISCLAIMERS = {
    "ky": (
        "Эскертүү: Бул ЖИ-жардамчы жеткиликтүүлүк чөйрөсү боюнча практикалык кеңештерди гана берет. "
        "Ал медициналык диагноз койбойт жана расмий курулуш же юридикалык корутундуну алмаштырбайт."
    ),
    "ru": (
        "Примечание: ИИ-помощник даёт практические рекомендации по доступной среде. "
        "Он не ставит медицинские диагнозы и не заменяет официальную строительную или юридическую экспертизу."
    ),
    "en": (
        "Note: This AI assistant provides practical accessibility recommendations only. "
        "It does not give medical diagnoses and does not replace official engineering or legal inspections."
    ),
}

MEDICAL_PATTERNS = re.compile(
    r"\b(диагноз|лечени\w*|таблетк\w*|дарылоо|дары|оорумду аныкта|diagnos\w*|prescrib\w*|medication|cure|symptom\w*)\b",
    re.IGNORECASE,
)

# Multilingual keyword hints to strengthen local DB retrieval across KY / RU / EN
KEYWORD_HINTS = {
    "mobility": ["пандус", "коляск", "кире бериш", "эшик", "босого", "лифт", "тротуар", "бордюр", "арык", "автобус", "аялдама", "ramp", "wheelchair", "elevator", "sidewalk", "curb", "entrance", "bus", "вход", "порог", "остановк"],
    "visual": ["брайль", "көрүү", "азиз", "тактил", "контраст", "шрифт", "окуу китеп", "braille", "blind", "vision", "tactile", "contrast", "зрение", "незряч", "слабовидящ", "табличк", "ступен"],
    "hearing": ["субтитр", "угуу", "дүлөй", "жаңсоо", "видео", "аудио", "экран", "кезек", "subtitle", "caption", "hearing", "deaf", "sign", "слух", "глух", "слабослышащ", "сурдо"],
    "sensory": ["сенсор", "тынч", "ызы-чуу", "жарык", "стресс", "аутизм", "пиктограмм", "sensory", "quiet", "noise", "light", "calm", "тихая", "шум", "мерцан"],
    "digital": ["сайт", "веб", "тиркеме", "портал", "клавиатура", "wcag", "скринридер", "экран окугуч", "website", "digital", "app", "keyboard", "screen reader", "цифров", "приложен"],
}

VENUE_HINTS = {
    "buildings": ["имарат", "мекеме", "оорукана", "цон", "банк", "дүкөн", "дарыкана", "здан", "поликлиник", "building", "clinic", "office", "ramp", "лифт", "эшик"],
    "education": ["мектеп", "университет", "жож", "окуу", "студент", "окуучу", "класс", "аудитория", "школ", "вуз", "лекц", "school", "university", "classroom", "student"],
    "transport": ["автобус", "троллейбус", "транспорт", "аялдама", "тротуар", "көчө", "жол", "өтмөк", "остановк", "улиц", "переход", "bus", "stop", "transport", "sidewalk", "street"],
    "digital": ["сайт", "веб", "видео", "субтитр", "онлайн", "тиркеме", "портал", "website", "video", "app", "online", "pdf", "wcag"],
}


def serialize_solution(sol: Solution) -> SolutionOut:
    return SolutionOut(
        id=sol.id,
        slug=sol.slug,
        country_code=sol.country_code,
        category=sol.category,
        venue_type=sol.venue_type,
        barrier_types=[b for b in sol.barrier_types.split(",") if b],
        effort_level=sol.effort_level,
        title_ky=sol.title_ky,
        title_ru=sol.title_ru,
        title_en=sol.title_en,
        summary_ky=sol.summary_ky,
        summary_ru=sol.summary_ru,
        summary_en=sol.summary_en,
        steps_ky=json.loads(sol.steps_ky),
        steps_ru=json.loads(sol.steps_ru),
        steps_en=json.loads(sol.steps_en),
        local_context_ky=sol.local_context_ky,
        local_context_ru=sol.local_context_ru,
        local_context_en=sol.local_context_en,
        standards_ref=sol.standards_ref,
    )


def search_local_solutions(
    db: Session,
    question: str,
    category: Optional[str] = None,
    venue_type: Optional[str] = None,
    limit: int = 3,
) -> List[SolutionOut]:
    """Search the Kyrgyzstan Solution Center database across KY, RU, and EN content."""
    solutions = db.query(Solution).all()
    q_lower = question.lower()
    tokens = [t for t in re.findall(r"[\w\-]+", q_lower) if len(t) >= 3]

    scored: list[tuple[int, Solution]] = []
    for sol in solutions:
        score = 0
        if category and sol.category == category:
            score += 6
        if venue_type and sol.venue_type == venue_type:
            score += 5

        for hint in KEYWORD_HINTS.get(sol.category, []):
            if hint in q_lower:
                score += 4
        for hint in VENUE_HINTS.get(sol.venue_type, []):
            if hint in q_lower:
                score += 3

        haystack = " ".join(
            [
                sol.title_ky,
                sol.title_ru,
                sol.title_en,
                sol.summary_ky,
                sol.summary_ru,
                sol.summary_en,
                sol.steps_ky,
                sol.steps_ru,
                sol.steps_en,
                sol.local_context_ky,
                sol.local_context_ru,
                sol.local_context_en,
                sol.barrier_types,
            ]
        ).lower()

        for tok in tokens:
            if tok in haystack:
                score += 2

        if score > 0:
            scored.append((score, sol))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    if not scored:
        # Provide top general solutions if question is broad
        fallback = [s for s in solutions if (not category or s.category == category)][:limit]
        return [serialize_solution(s) for s in fallback]
    return [serialize_solution(s) for _, s in scored[:limit]]


def _format_solutions_context(solutions: List[SolutionOut]) -> str:
    if not solutions:
        return "No directly matching local solution entries were found."
    blocks = []
    for idx, sol in enumerate(solutions, start=1):
        steps_text = "\n".join(f"  - {step}" for step in sol.steps_ky)
        blocks.append(
            f"[Solution {idx}: {sol.slug}]\n"
            f"Category: {sol.category} | Venue: {sol.venue_type} | Effort: {sol.effort_level}\n"
            f"Title (KY): {sol.title_ky}\n"
            f"Title (RU): {sol.title_ru}\n"
            f"Title (EN): {sol.title_en}\n"
            f"Summary (KY): {sol.summary_ky}\n"
            f"Steps (KY):\n{steps_text}\n"
            f"Kyrgyzstan context (KY): {sol.local_context_ky}\n"
            f"Standards reference: {sol.standards_ref}"
        )
    return "\n\n".join(blocks)


def _build_local_fallback_answer(
    req: AssistantRequestIn, solutions: List[SolutionOut], target_lang: str, is_medical: bool
) -> str:
    if is_medical:
        if target_lang == "ky":
            return (
                "Мен медициналык диагноз койбойм жана дарылоо сунуштабайм — мындай суроолор боюнча "
                "дарыгерге кайрылыңыз.\n\n"
                "Бирок сизге имараттардагы, транспорттогу, билим берүүдөгү же сайттардагы "
                "жеткиликтүүлүк тоскоолдуктарын чечүү боюнча практикалык кеңеш бере алам."
            )
        if target_lang == "ru":
            return (
                "Я не ставлю медицинские диагнозы и не назначаю лечение — по вопросам здоровья "
                "обратитесь к квалифицированному врачу.\n\n"
                "Я могу помочь разобрать барьеры доступной среды (здания, транспорт, учёба, сайты) "
                "и подобрать практические улучшения для Кыргызстана."
            )
        return (
            "I cannot provide medical diagnoses or treatment advice—please consult a qualified healthcare professional.\n\n"
            "I can help analyze physical, sensory, or digital accessibility barriers and recommend practical improvements for Kyrgyzstan."
        )

    lines: list[str] = []
    if target_lang == "ky":
        lines.append("Кыргызстан Чечимдер Борборунун базасы боюнча практикалык сунуштар:")
        for idx, sol in enumerate(solutions, start=1):
            lines.append(f"\n{idx}. {sol.title_ky}")
            lines.append(sol.summary_ky)
            for step in sol.steps_ky[:3]:
                lines.append(f"• {step}")
            if sol.local_context_ky:
                lines.append(f"Жергиликтүү кеңеш: {sol.local_context_ky}")
        lines.append(
            "\n(Толук Gemini + LangChain талдоосун иштетүү үчүн `.env` файлына `GEMINI_API_KEY` кошуңуз.)"
        )
    elif target_lang == "ru":
        lines.append("Практические рекомендации из базы Центра решений Кыргызстана:")
        for idx, sol in enumerate(solutions, start=1):
            lines.append(f"\n{idx}. {sol.title_ru}")
            lines.append(sol.summary_ru)
            for step in sol.steps_ru[:3]:
                lines.append(f"• {step}")
            if sol.local_context_ru:
                lines.append(f"Контекст для КР: {sol.local_context_ru}")
        lines.append(
            "\n(Чтобы включить полный анализ через LangChain + Gemini, добавьте `GEMINI_API_KEY` в файл `.env`.)"
        )
    else:
        lines.append("Practical recommendations from the Kyrgyzstan Solution Center database:")
        for idx, sol in enumerate(solutions, start=1):
            lines.append(f"\n{idx}. {sol.title_en}")
            lines.append(sol.summary_en)
            for step in sol.steps_en[:3]:
                lines.append(f"• {step}")
            if sol.local_context_en:
                lines.append(f"Kyrgyzstan context: {sol.local_context_en}")
        lines.append(
            "\n(Add `GEMINI_API_KEY` to `.env` to enable full LangChain + Gemini reasoning.)"
        )
    return "\n".join(lines)


def ask_accessibility_assistant(db: Session, req: AssistantRequestIn) -> AssistantResponseOut:
    """Run LangChain + Gemini grounded on the local SQLite Solution Center, with safe fallback."""
    target_lang = "ky" if req.simple_kyrgyz else req.language
    matched_solutions = search_local_solutions(
        db=db,
        question=req.question,
        category=req.category,
        venue_type=req.venue_type,
        limit=3,
    )
    is_medical = bool(MEDICAL_PATTERNS.search(req.question))

    if settings.GEMINI_API_KEY:
        try:
            from langchain_core.output_parsers import StrOutputParser
            from langchain_core.prompts import ChatPromptTemplate
            from langchain_google_genai import ChatGoogleGenerativeAI

            lang_instruction = {
                "ky": "Respond in clear, natural, simple Kyrgyz (жөнөкөй жана табигый кыргыз тилинде). Avoid awkward word-for-word translation.",
                "ru": "Respond in clear, practical Russian.",
                "en": "Respond in clear, practical English.",
            }[target_lang]

            if req.simple_kyrgyz:
                lang_instruction = (
                    "Explain everything in very simple, friendly, natural Kyrgyz (жөнөкөй кыргыз тилинде) "
                    "using short sentences and easy-to-follow numbered steps."
                )

            system_prompt = (
                "You are the AI Accessibility Advisor for 'Invisible World — Kyrgyzstan Edition', "
                "an accessibility platform focused on the Kyrgyz Republic.\n"
                "Rules you MUST follow:\n"
                "1. Understand questions written in Kyrgyz, Russian, or English.\n"
                f"2. {lang_instruction}\n"
                "3. Analyze the accessibility barrier clearly and recommend realistic, practical improvements "
                "adapted to Kyrgyzstan's context (buildings, schools, universities, public transport, digital services, winter weather, bilingual signage).\n"
                "4. Ground your advice in the Kyrgyzstan Solution Center database excerpts provided below. "
                "Mention relevant local steps concisely.\n"
                "5. STRICT SAFETY: NEVER provide medical diagnoses, health assessments, medication/treatment advice, "
                "legal guarantees, or unverified statistics. If asked a medical question, politely state you only advise "
                "on physical, sensory, and digital accessibility environments and refer the user to a doctor.\n"
                "6. Keep the answer well-structured, concise, and immediately useful."
            )

            prompt = ChatPromptTemplate.from_messages(
                [
                    ("system", system_prompt),
                    (
                        "human",
                        "User question: {question}\n"
                        "Optional context — Category: {category}, Venue: {venue_type}, Region: {region_id}\n\n"
                        "Matched entries from Kyrgyzstan Solution Center database:\n{solutions_context}",
                    ),
                ]
            )

            llm = ChatGoogleGenerativeAI(
                model=settings.GEMINI_MODEL,
                google_api_key=settings.GEMINI_API_KEY,
                temperature=0.3,
            )

            chain = prompt | llm | StrOutputParser()
            answer = chain.invoke(
                {
                    "question": req.question,
                    "category": req.category or "not specified",
                    "venue_type": req.venue_type or "not specified",
                    "region_id": req.region_id or "Kyrgyzstan (general)",
                    "solutions_context": _format_solutions_context(matched_solutions),
                }
            )

            return AssistantResponseOut(
                answer=answer.strip(),
                mode="gemini_langchain",
                model=settings.GEMINI_MODEL,
                language=target_lang,
                matched_solutions=matched_solutions,
                disclaimer=DISCLAIMERS[target_lang],
            )
        except Exception:
            # Fall back safely to the local Solution Center database without crashing the UX
            pass

    fallback_answer = _build_local_fallback_answer(req, matched_solutions, target_lang, is_medical)
    return AssistantResponseOut(
        answer=fallback_answer,
        mode="local_knowledge_base",
        model="kyrgyzstan-solution-center-db",
        language=target_lang,
        matched_solutions=matched_solutions,
        disclaimer=DISCLAIMERS[target_lang],
    )
