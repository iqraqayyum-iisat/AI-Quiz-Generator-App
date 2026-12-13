import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq")

# Sidebar configuration
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Groq API Key",
        value=os.getenv("GROQ_API_KEY", ""),
        type="password",
        help="Or set GROQ_API_KEY in a .env file or environment variable.",
    )
    model = st.text_input(
        "Model",
        value=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        help="Enter a model available on your Groq account.",
    )


def generate_quiz(client: Groq, model_name: str, topic: str, difficulty: str, num_questions: int) -> list[dict]:
    system_prompt = (
        "You are a helpful quiz generator. Return ONLY a valid JSON array of objects. "
        "Each object must have these exact keys:\n"
        '- "question": string\n'
        '- "options": array of 4 strings\n'
        '- "answer": string (must match one of the 4 options exactly)\n'
        '- "explanation": short string explaining why the answer is correct'
    )
    user_prompt = (
        f"Create a {num_questions}-question multiple-choice quiz about '{topic}' "
        f"at a '{difficulty}' difficulty level."
    )

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.7,
        response_format={"type": "json_object"},
    )

    raw_content = response.choices[0].message.content or "{}"
    parsed = json.loads(raw_content)

    # Handle either a top-level list or a dict wrapping a list (e.g., {"questions": [...]})
    if isinstance(parsed, list):
        questions = parsed
    elif isinstance(parsed, dict):
        questions = next((v for v in parsed.values() if isinstance(v, list)), [])
    else:
        questions = []

    return questions


# Quiz setup form
with st.form("quiz_form"):
    topic = st.text_input("Topic", placeholder="e.g., Python basics, World History, Solar System")
    col1, col2 = st.columns(2)
    with col1:
        difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
    with col2:
        num_questions = st.slider("Number of Questions", min_value=1, max_value=10, value=5)
    submitted = st.form_submit_button("Generate Quiz", type="primary")

if submitted:
    if not api_key.strip():
        st.error("Please enter your Groq API key in the sidebar or set `GROQ_API_KEY`.")
    elif not topic.strip():
        st.warning("Please enter a topic first.")
    else:
        try:
            with st.spinner("Generating your quiz..."):
                client = Groq(api_key=api_key.strip())
                quiz_data = generate_quiz(client, model.strip(), topic.strip(), difficulty, num_questions)

            if not quiz_data:
                st.error("No questions were returned. Try generating again or changing the model.")
            else:
                st.session_state["quiz_data"] = quiz_data
                st.session_state["submitted_answers"] = False
        except json.JSONDecodeError:
            st.error("The model returned invalid JSON. Please try again.")
        except Exception as exc:
            st.error(f"Error generating quiz: {exc}")

# Render interactive quiz if available
if "quiz_data" in st.session_state and st.session_state["quiz_data"]:
    quiz_data = st.session_state["quiz_data"]
    st.divider()
    st.subheader("Take the Quiz")

    user_choices = {}
    for idx, item in enumerate(quiz_data):
        q_text = item.get("question", f"Question {idx + 1}")
        options = item.get("options", [])
        if options:
            user_choices[idx] = st.radio(
                f"**Q{idx + 1}. {q_text}**",
                options=options,
                key=f"q_{idx}",
                index=None,
            )

    if st.button("Submit Answers"):
        st.session_state["submitted_answers"] = True

    if st.session_state.get("submitted_answers"):
        score = 0
        st.divider()
        st.subheader("Results")

        for idx, item in enumerate(quiz_data):
            correct = item.get("answer", "")
            explanation = item.get("explanation", "")
            chosen = user_choices.get(idx)

            if chosen == correct:
                score += 1
                st.success(f"**Q{idx + 1}:** Correct! ({correct})")
            else:
                st.error(f"**Q{idx + 1}:** Your answer: *{chosen or 'No answer'}* | Correct answer: **{correct}**")

            if explanation:
                st.caption(f"Explanation: {explanation}")

        st.info(f"**Final Score:** {score} / {len(quiz_data)}")