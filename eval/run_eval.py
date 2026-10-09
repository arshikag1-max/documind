import sys
sys.path.append(".")

from dotenv import load_dotenv
load_dotenv()

from app.rag import ask_question, process_document
from eval.test_questions import test_cases

# Original document reload karo (sahi testing ke liye)
file = open("docs/sample_data/notes.txt", "r", encoding="utf-8")
text = file.read()
file.close()
process_document(text)

total = len(test_cases)
correct = 0

print("Running evaluation...\n")

for i in range(len(test_cases)):
    question = test_cases[i]["question"]
    expected_keyword = test_cases[i]["expected_keyword"]

    answer, sources = ask_question(question)

    is_correct = expected_keyword.lower() in answer.lower()
    if is_correct:
        correct = correct + 1
        result = "PASS"
    else:
        result = "FAIL"

    print("Question:", question)
    print("Expected keyword:", expected_keyword)
    print("Answer:", answer)
    print("Result:", result)
    print()

accuracy = (correct / total) * 100
print("Total:", total, "| Correct:", correct, "| Accuracy:", round(accuracy, 1), "%")