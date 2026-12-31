# These are fictional example responses, NOT actual outputs from an AI model.
tickets = ["I cannot log in", "My invoice is wrong", "The app crashes", "Request a feature"]
expected = ["account", "billing", "technical", "other"]

basic = ["technical", "billing", "technical", "technical"]
detailed = ["account", "billing", "technical", "technical"]

basic_correct = 0
detailed_correct = 0

for i in range(len(tickets)):
    if basic[i] == expected[i]:
        basic_correct += 1
    if detailed[i] == expected[i]:
        detailed_correct += 1
    print(tickets[i])
    print("Expected:", expected[i], "| Basic:", basic[i], "| Detailed:", detailed[i])

total = len(tickets)
print("\nMock results (correct / total):")
print("Basic:", basic_correct, "/", total)
print("Detailed:", detailed_correct, "/", total)
