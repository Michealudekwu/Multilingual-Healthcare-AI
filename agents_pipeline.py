from agents import check_emergency
import time
import logging
from agents.agent_call import AgentCallError, AuthenticationError, JSONParseError, SAFETY_DISCLAIMER
from agents.struct_agent import agent1_structure_symptoms
from agents.QA_agent import agent1_5_generate_questions, agent1_5_synthesise
from agents.clinical_agent import agent2_clinical_reasoning
from agents.simplify_agent import agent3_simplify
from agents.doctors_rep import generate_doctors_report

def start_session(user_text: str) -> dict:
    """
    Stage 1: Run Agent 1 (symptom structuring) then Agent 1.5 (question generation).

    Returns one of:
      - Emergency dict  → show emergency message, stop pipeline
      - Error dict      → something went wrong
      - Questions dict:
          {
            "stage": "awaiting_answers",
            "structured_symptoms": {...},   # save this for complete_session()
            "questions": [...],             # show these to the user
            "reasoning": "...",
            "detected_language": "english|pidgin"
          }
    """
    if not user_text or not user_text.strip():
        return {"error": True, "message": "No input provided. Please describe your symptoms."}

    emergency = check_emergency(user_text)
    if emergency:
        return emergency

    try:
        structured = agent1_structure_symptoms(user_text)
        detected_language = structured.get("detected_language", "english")
        time.sleep(2)

        followup = agent1_5_generate_questions(structured)

        return {
            "stage": "awaiting_answers",
            "structured_symptoms": structured,
            "questions": followup.get("questions", []),
            "reasoning": followup.get("reasoning", ""),
            "detected_language": detected_language,
        }

    except AuthenticationError as e:
        logging.error("Authentication: %s", e)
        return {"error": True, "error_type": "auth", "message": str(e)}
    except AgentCallError as e:
        logging.error("API call failed: %s", e)
        return {"error": True, "error_type": "api_failure", "message": "Could not reach the assistant. Check your connection and try again."}
    except JSONParseError as e:
        logging.error("JSON parse error: %s", e)
        return {"error": True, "error_type": "parse_failure", "message": "The assistant returned an unexpected response. Please try again."}
    except Exception as e:
        logging.exception("Unexpected error in start_session: %s", e)
        return {"error": True, "error_type": "unexpected", "message": "An unexpected error occurred. Please try again."}


def complete_session(structured_symptoms: dict, questions: list, answers: str) -> dict:
    """
    Stage 2: Synthesise answers, run clinical reasoning, produce final output.

    Args:
        structured_symptoms: Agent 1 output saved from start_session()
        questions:           The follow-up questions that were shown to the user
        answers:             The patient's free-text answers

    Returns a final result dict or an error dict.
    """
    emergency = check_emergency(answers)
    if emergency:
        return emergency

    try:
        enriched = agent1_5_synthesise(structured_symptoms, questions, answers)
        detected_language = enriched.get(
            "detected_language", structured_symptoms.get("detected_language", "english")
        )
        time.sleep(2)

        clinical = agent2_clinical_reasoning(enriched)
        time.sleep(2)

        simplified_message = agent3_simplify(clinical, detected_language)

        return {
            "stage": "complete",
            "structured_symptoms": structured_symptoms,
            "enriched_symptoms": enriched,
            "possible_conditions": clinical.get("possible_conditions", []),
            "remedies": clinical.get("remedies", []),
            "warning_signs": clinical.get("warning_signs", []),
            "seek_care_urgency": clinical.get("seek_care_urgency", ""),
            "simplified_message": simplified_message,
            "detected_language": detected_language,
            "disclaimer": SAFETY_DISCLAIMER,
        }

    except AuthenticationError as e:
        logging.error("Authentication: %s", e)
        return {"error": True, "error_type": "auth", "message": str(e)}
    except AgentCallError as e:
        logging.error("API call failed: %s", e)
        return {"error": True, "error_type": "api_failure", "message": "Could not reach the assistant. Check your connection and try again."}
    except JSONParseError as e:
        logging.error("JSON parse error: %s", e)
        return {"error": True, "error_type": "parse_failure", "message": "The assistant returned an unexpected response. Please try again."}
    except Exception as e:
        logging.exception("Unexpected error in complete_session: %s", e)
        return {"error": True, "error_type": "unexpected", "message": "An unexpected error occurred. Please try again."}

if __name__ == "__main__":
    print("=== Healthcare Assistant (CLI Test) ===\n")

    user_input = input("Describe your symptoms: ").strip()

    # Stage 1
    session = start_session(user_input)

    if session.get("emergency"):
        print("\n🚨", session["message"])
    elif session.get("error"):
        print("\n❌ Error:", session["message"])
    elif session.get("stage") == "awaiting_answers":
        print("\n📋 A few follow-up questions to help us understand better:\n")
        for q in session["questions"]:
            print(f"  {q['id']}. {q['text']}")

        print("\nPlease answer the questions above (you can answer them all together):")
        answers = input("> ").strip()

        # Stage 2
        result = complete_session(
            structured_symptoms=session["structured_symptoms"],
            questions=session["questions"],
            answers=answers,
        )

        if result.get("error"):
            print("\n❌ Error:", result["message"])
        else:
            print("\n" + "=" * 50)
            print(result["simplified_message"])
            print("=" * 50)
            print(f"\n⏰ Seek care: {result.get('seek_care_urgency', 'N/A')}")
            print(f"\n⚠️  {result['disclaimer']}")

            # Stage 3 — optional doctor's report
            want_report = input("\nGenerate a doctor's report to bring to the hospital? (y/n): ").strip().lower()
            if want_report == "y":
                final = generate_doctors_report(result)
                if final.get("error"):
                    print("\n❌ Error generating report:", final["message"])
                else:
                    print("\n" + "=" * 50)
                    print(final["doctors_report"])
                    print("=" * 50)
