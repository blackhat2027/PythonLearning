
import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# Load environment variables from .env
load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")

# Check API key
if not os.getenv("OPENAI_API_KEY"):
    raise ValueError("OPENAI_API_KEY not found. Please check your .env file.")

# Initialize the LangChain model
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0
)

# Define the prompt
prompt = """
Give me exactly 5 healthy breakfast ideas.

Format requirements:
1. Number each idea from 1 to 5.
2. Keep each idea to one line.
3. Do not include any introduction or preamble.
4. Consider balanced nutrition, including protein, fibre,
   healthy fats and complex carbohydrates.
"""

# Get response from the model
reply = llm.invoke(prompt)

# Assignment requirement: print the complete message object once
print("COMPLETE MESSAGE OBJECT:")
print(reply)

# Print only the actual response text
print("\nFIVE HEALTHY BREAKFAST IDEAS:")
print(reply.content)
