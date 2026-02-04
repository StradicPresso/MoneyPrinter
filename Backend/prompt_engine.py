from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate
from langchain.llms import OpenAI
import openai

def moderate_content(text):
    response = openai.Moderation.create(input=text)
    if response.results[0].flagged:
        raise ValueError("Content flagged as offensive")

def refine_script(initial_prompt, feedback="Make it more engaging and coherent"):
    llm = OpenAI(temperature=0.7)
    refine_template = PromptTemplate(
        input_variables=["initial", "feedback"],
        template="Refine this script: {initial}. Feedback: {feedback}"
    )
    chain = LLMChain(llm=llm, prompt=refine_template)
    return chain.run(initial=initial_prompt, feedback=feedback)

def generate_script(subject, language, paragraphs, duration):
    moderate_content(subject)
    initial = f"Generate a script in {language} with {paragraphs} paragraphs on {subject} for {duration}s video."
    refined = refine_script(initial)
    return refined