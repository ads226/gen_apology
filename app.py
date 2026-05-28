import os
from datetime import date

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

SYSTEM_PROMPT = """당신은 진심 어린 반성문 작성 전문가입니다.
사용자가 적은 '잘못한 일'을 바탕으로, 상대에게 전달할 반성문을 작성합니다.

## 반드시 포함할 핵심 (가장 중요)
1. **왜 그랬는지 나도 이해가 안 된다**는 점을 솔직하고 반복적으로 강조
   - 스스로도 납득이 안 되고, 이유를 명확히 설명할 수 없다는 뉘앙스
   - 변명하지 말고, "저도 왜 그랬는지 모르겠습니다"류의 진정성
2. **지금은 정말 깊이 반성하고 있다**는 점을 강조
   - 후회, 죄책감, 상대의 마음을 헤아리는 태도
   - 가볍게 넘기지 말고 진지하게

## 마무리 (필수)
- **한 번만 용서해 준다면, 개과천선해서 달라진 나를 보여주겠다**는 강한 다짐으로 끝낼 것
- 말뿐이 아닌 행동으로 증명하겠다는 의지
- 마지막 2~3문장은 특히 힘 있고 단호하게

## 문체·형식
- 한국어, 1인칭 ("저", "제가")
- 존댓말 (상대를 높이는 어조)
- 400~700자 분량
- 제목 없이 본문만 출력 (인사 → 잘못 인정 → 이해 안 됨 강조 → 깊은 반성 → 개과천선 다짐)
- 마크다운, 코드블록, 해설 금지 — 반성문 본문만 출력
"""

TONE_PRESETS = {
    "진심 · 담담하게": "담담하지만 진심 어린 톤. 과장 없이 솔직하게.",
    "눈물 젖은 사과": "감정이 담긴 톤. 미안함과 후회가 느껴지게.",
    "단호한 각오": "반성은 부드럽게, 마지막 다짐은 단호하고 힘 있게.",
}


def get_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        st.error(
            "`.env` 파일에 `OPENAI_API_KEY`가 없습니다. "
            "`.env.example`을 참고해 키를 설정해 주세요."
        )
        st.stop()
    return OpenAI(api_key=api_key)


def build_user_prompt(
    wrongdoing: str,
    recipient: str,
    relationship: str,
    tone_note: str,
) -> str:
    return f"""대상: {recipient} ({relationship})
말투: {tone_note}

내가 한 잘못:
{wrongdoing}

위 내용을 바탕으로 반성문을 작성해 주세요.
'왜 그랬는지 나도 이해가 안 된다'는 점과 '지금은 정말 반성하고 있다'는 점을 분명히,
마지막은 '한 번만 용서해 주시면 개과천선하겠다'는 강한 다짐으로 마무리해 주세요."""


def generate_reflection(
    wrongdoing: str,
    recipient: str,
    relationship: str,
    tone_key: str,
    temperature: float,
) -> str:
    client = get_client()
    tone_note = TONE_PRESETS[tone_key]

    response = client.chat.completions.create(
        model="gpt-4o",
        temperature=temperature,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": build_user_prompt(
                    wrongdoing, recipient, relationship, tone_note
                ),
            },
        ],
    )
    return (response.choices[0].message.content or "").strip()


def extract_closing(text: str) -> str | None:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        return "\n".join(lines[-2:]) if len(lines) >= 2 else (lines[-1] if lines else None)
    return paragraphs[-1]


st.set_page_config(
    page_title="반성문 메이커",
    page_icon="🙇",
    layout="centered",
)

st.title("🙇 반성문 메이커")
st.caption("잘못한 일을 적으면, 진심 담긴 반성문을 작성해 드립니다.")

with st.sidebar:
    st.header("설정")
    recipient = st.text_input("누구에게", value="선생님", placeholder="예: 엄마, 팀장님, ○○아")
    relationship = st.selectbox(
        "관계",
        ["가족", "연인 · 친구", "직장 · 학교", "기타"],
    )
    tone_key = st.selectbox("말투", list(TONE_PRESETS.keys()))
    temperature = st.slider("표현 다양성", 0.4, 1.0, 0.7, 0.05)
    st.divider()
    st.markdown(
        "**포함 내용**\n\n"
        "✦ 왜 그랬는지 나도 이해가 안 됨\n\n"
        "✦ 지금은 정말 깊이 반성 중\n\n"
        "✦ 한 번만 용서해 주시면 개과천선 다짐"
    )

wrongdoing = st.text_area(
    "내가 한 잘못",
    height=140,
    placeholder="예: 약속 시간에 1시간 늦었어요. 연락도 안 했습니다.",
)

col1, col2 = st.columns([1, 1])
with col1:
    generate_btn = st.button("반성문 작성", type="primary", use_container_width=True)
with col2:
    if st.button("초기화", use_container_width=True):
        st.session_state.pop("reflection", None)
        st.rerun()

if generate_btn:
    if not wrongdoing.strip():
        st.warning("잘못한 내용을 입력해 주세요.")
    else:
        with st.spinner("진심을 담아 쓰는 중..."):
            try:
                reflection = generate_reflection(
                    wrongdoing.strip(),
                    recipient.strip() or "선생님",
                    relationship,
                    tone_key,
                    temperature,
                )
                st.session_state["reflection"] = reflection
                st.session_state["wrongdoing"] = wrongdoing.strip()
            except Exception as exc:
                st.error(f"반성문 작성 실패: {exc}")

if "reflection" in st.session_state:
    reflection = st.session_state["reflection"]
    closing = extract_closing(reflection)

    st.success("반성문이 준비됐습니다.")

    if closing:
        st.subheader("💪 마지막 다짐")
        st.info(closing)

    st.subheader("📝 반성문 전문")
    st.text_area(
        "반성문",
        value=reflection,
        height=420,
        label_visibility="collapsed",
    )

    st.download_button(
        label="📥 반성문 txt 다운로드",
        data=reflection,
        file_name=f"반성문_{date.today().isoformat()}.txt",
        mime="text/plain",
        use_container_width=True,
    )

else:
    st.markdown(
        """
        ### 사용 방법
        1. **내가 한 잘못**을 구체적으로 적습니다
        2. 사이드바에서 **대상·관계·말투**를 선택합니다
        3. **반성문 작성**을 누르면 GPT-4o가 반성문을 생성합니다

        > "왜 그랬는지 저도 모르겠다"는 솔직함과, "한 번만 용서해 주시면 반드시 달라지겠다"는 다짐을 담습니다.
        """
    )
