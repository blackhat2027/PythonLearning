
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# Load environment variables from .env
load_dotenv(override=True)

# Initialize OpenAI model
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0
)

# Define three different prompts
prompts = [
    "Explain Artificial Intelligence in simple terms.",
    "What are the five important responsibilities of a Product Owner?",
    "Explain how Generative AI can improve platform products."
]

# Execute each prompt
for index, prompt in enumerate(prompts, start=1):
    print("\n" + "=" * 60)
    print(f"RUN {index}")
    print("=" * 60)

    print("\nPrompt:")
    print(prompt)

    try:
        response = llm.invoke(prompt)

        print("\nAI Response:")
        print(response.content)

    except Exception as error:
        print(f"\nError occurred: {error}")

print("\nAll three prompts have been processed!")
