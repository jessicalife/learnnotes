from playwright.sync_api import sync_playwright
from pathlib import Path
import pandas as pd
import time

# Configuration
base_dir = Path(r"C:\Jessica\2026\AgenticAI\Agentic_AI\rag_evaluation\Test File\FileSet1")
excel_path = base_dir / "Evaluation_3q.xlsx"
result_path = base_dir / "Evaluation_results.xlsx"
pdf_dir = base_dir / "pdf_evidence"
DEV_URL = "https://app-gia-dev-euw-agentic-ai.azurewebsites.net/"
DOCUMENT_STORE = "testfile1 All agents"


def get_ai_answer(page, question):
    # Start a new chat and select the document store
    page.get_by_role("link", name="New chat").click()
    page.get_by_role("button", name="Select Document Stores").click()
    page.get_by_role("checkbox", name=DOCUMENT_STORE).check()
    page.get_by_role("button", name="Save Document Store selection").click()

    # Submit the question
    page.get_by_role("textbox", name="Type your prompt here...").fill(question)
    send_button = page.get_by_role("button", name="Send", exact=True)
    stop_button = page.get_by_role("button", name="Stop generating")

    start = time.perf_counter()
    send_button.click()

    # Wait for AI to start and finish generating
    stop_button.wait_for(state="visible", timeout=60000)
    stop_button.wait_for(state="hidden", timeout=300000)
    send_button.wait_for(state="visible")
    elapsed = round(time.perf_counter() - start, 2)

    # Copy the response
    copy_button = page.get_by_label("Copy response").last
    copy_button.wait_for(state="visible", timeout=60000)
    copy_button.click()
    page.get_by_role("button", name="Confirm and proceed").click(timeout=60000)
    answer = page.evaluate("navigator.clipboard.readText()")
    if not answer.strip():
        raise ValueError("The copied AI response is empty.")

    return answer, elapsed


def save_pdf(page, pdf_path):
    try:
        page.pdf(path=str(pdf_path), format="A4", print_background=True)
        print(f"PDF saved: {pdf_path}")
    except Exception as exc:
        print(f"PDF generation failed: {exc}")


def main():
    df = pd.read_excel(excel_path, sheet_name="Evaluation")
    df["actual_answer"] = ""
    df["elapsed_seconds"] = float("nan")
    pdf_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            channel="chrome",
            headless=False,
            args=["--start-maximized"]
        )
        try:
            page = browser.new_page(no_viewport=True)
            page.context.grant_permissions(["clipboard-read", "clipboard-write"])
            page.goto(DEV_URL)

            for index, row in df.iterrows():
                question = row["question"]
                question_id = row["question id"]
                print(f"Testing {question_id}...")

                answer, elapsed = get_ai_answer(page, question)
                df.at[index, "actual_answer"] = answer
                df.at[index, "elapsed_seconds"] = elapsed
                df.to_excel(result_path, sheet_name="Evaluation", index=False)
                save_pdf(page, pdf_dir / f"{question_id}.pdf")

                print(f"{question_id} completed in {elapsed:.2f} seconds.")

            print(f"Results saved: {result_path}")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
