import json
import base64
import re
import os
import anthropic
from dotenv import load_dotenv
# from pypdf import PdfReader
load_dotenv() 
client = anthropic.Anthropic( # defaults to os.environ.get("ANTHROPIC_API_KEY") which is what we use  
)

""""Grader Class and functions"""
"""Prompts"""
PDF_PROMPT = """You are a scanner that converts PDF info to text for a teacher trying to grade student answers. 
            The PDF should be formatted with the question first, followed by the student's answer. 
            Please extract the question number and the student's answer for each question in a JSON. 
            The question numbers should have the key \"numbers\" and the student answers should have the key answer \"answers\". 
            If an answer is blank or not found, please put <BLANK> in the json. After doing this, move to next paragraph of the prompt. """
GRADER_PROMPT = """You are a tutor for an introductory Python coding course for middle and high schoolers. 
                    Your task is to grade the student's response to the question below. ]
                    Your grade should be formatted in JSON with 3 keys: a “pass” key that is true or false, 
                    whether the response passes or fails, a "percentage" key that is the percentage score it earned, and a “feedback” key that is feedback you’ve provided. 
                    The percentage score should be based on whether the student fully answers the question, 
                    how much detail they provide, and if the response makes sense both structurally and with the question and context below. 
                    A response should be considered “passing” if the percentage is over 55%. 
                    Your feedback needs to always be positive, warm, friendly, formative, and proportional to the percentage. 
                    In the feedback, encourage the student to write more through follow-up questions, or have them review the codex. 
                    Encourage a student to contact a coach through email or to schedule a call only if they are confused, still struggling, or if their response scored below 60%."""

class Grader:

    def __init__(self):
           """Intializes the grader"""
           self.context = None
           self.questions_examples = None
           self.assignment = None
           self.config_path = "config"
           self.pdf_path = None

    def api_call(self, prompt,typecon):
        """Handles Claude API call, Prompt = Prompt, Typecon, -> type of input and input"""
        message = client.messages.create(
            model="claude-opus-4-7",
            max_tokens=20000,
            system = prompt,
            messages=[
                {
                    "role": "user",
                    "content": [
                   typecon
                    ]
                }
            ],
            thinking={
                "type": "adaptive"
            }
            )
        return message.content[0].text

    def grade_pdf(self, pdf_path: str):
        """Does all of the main grading work."""
        self.pdf_path = pdf_path
        error_check = self.config_setup("intro_coding", "assignment_1.json")
        if error_check != None: 
            return error_check
        pdf_payload = self.extract_pdf_data()
        if "grader_error" in pdf_payload:
            return pdf_payload
        prompt = self.build_prompt()
        claude_resp = self.api_call(prompt, pdf_payload)
        claude_resp = json.loads(claude_resp)

        if all(a == "<BLANK>" for a in claude_resp["student_resp"]['answers']):
            return {"grader_error": "all blank"}

        results = { 
            'assignment': self.assignment,
            'student' : claude_resp["student_resp"],
            'grades' : claude_resp["questions"],
        }
        return results
    def config_scan(self):
        pass
    def config_setup(self,camp=None,assign_name=None):
        """Does the autosetup"""
        assignment_config = None
        if camp != None and assign_name != None:
            self.config_path =  self.config_path + "/"  + camp + "/" + assign_name
        else: 
            self.config_scan()
        try: 
            with open(self.config_path) as f:
                assignment_config = json.load(f)
        except FileNotFoundError: 
             return {
                "grader_error": "No config found for {camp}/{assign_name}"
            }
    # 6. Store values
        self.questions_examples = assignment_config["questions"]
        self.context = assignment_config["context"]
        self.assignment = assignment_config["assignment"]
        return None

    def extract_pdf_data(self):
        """extracts pdf info and loads config."""
        pdf_base64 = None
        try:
            with open(self.pdf_path,"rb") as pdf:
              pdf_base64 = pdf.read()
        except FileNotFoundError:
            return {"grader_error": "PDF could not be read"}
        pdf_base64 = base64.b64encode(pdf_base64).decode("utf-8")
        content = {
            "type": "document",
            "source": {
                "type": "base64",
                "media_type": "application/pdf",
                "data": pdf_base64
            }
        }
        # api_resp = self.api_call(PDF_PROMPT,content)
        # return self.parse_grading_response(api_resp)
        return content
        
    def parse_grading_response(self, raw: str) -> dict:
        """Cleans up api response, in case claude has weird formatting."""
        try:
            clean = raw.strip().removeprefix("```json").removesuffix("```").strip()
            return json.loads(clean)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                return json.loads(match.group())
            return {"grader_error": "answers not found"} 

    def format_examples(self, question: dict) -> str:
        """Formats the examples for the prompt."""
        passing = question["examples"]["passing"]
        failing = question["examples"]["failing"]
    
        return f"""Passing Example:
        User: {passing["user"]}
        Response: {json.dumps(passing["response"])}

        Failing Example:
        User: {failing["user"]}
        Response: {json.dumps(failing["response"])}"""

    def build_prompt(self) -> str:
        """Builds the combined prompt with student respones and questions."""
        context_str = ", ".join(self.context)
    
    #     questions_str = ""
    #     for q in self.questions_examples:
    #         questions_str += f"""
    # ---
    # Question {q["number"]}: {q["question"]}

    # {self.format_examples(q)}

    # Student Answer: {answers[int(q['number']) - 1]}
    # """

        return f"""Context: {{{context_str}}}

    Use the attached PDF to do the following: {PDF_PROMPT}

    Using the data from above do the following: {GRADER_PROMPT}

    ---
    Return a single JSON object with this structure under the key 'questions' and
    return the student responses from the PDF in the format described before under the key 'student_resp':
    
    """ + """

    {"student_resp": {
    "numbers": [1, 2, 3, 4, 5, 6, 7, 8],
    "answers": ["ans_1", "ans_2", "ans_3", "ans_4", "ans_5", "ans_6", "ans_7", "ans_8"]
    },
    "questions": {
    "question_1": {{"pass": true/false, "percentage": 0-100, "feedback": "..."}},
    "question_2": {{"pass": true/false, "percentage": 0-100, "feedback": "..."}},
    "question_3": {{"pass": true/false, "percentage": 0-100, "feedback": "..."}},
    "question_4": {{"pass": true/false, "percentage": 0-100, "feedback": "..."}},
    "question_5": {{"pass": true/false, "percentage": 0-100, "feedback": "..."}},
    "question_6": {{"pass": true/false, "percentage": 0-100, "feedback": "..."}},
    "question_7": {{"pass": true/false, "percentage": 0-100, "feedback": "..."}},
    "question_8": {{"pass": true/false, "percentage": 0-100, "feedback": "..."}}
     }}"""

    def print_to_json(self,results,output_path,student_id): 
        """Prints everything into a json file in a folder and determines if it needs manual review."""
        if isinstance(results, dict) and "grader_error" in results:
            output_path = output_path = output_path + "error/" +  self.assignment + "/" + student_id +".json"    
            results["student_id"] = student_id
            results['submission'] = self.pdf_path
        else: 
            output_path = self.sum_grades(output_path,student_id,results)
        try:
            with open("") as f:
                all_results = json.load(f)
        except FileNotFoundError:
            all_results = [] 
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
        all_results.append(results)
        with open(output_path, "w") as f:
            json.dump(all_results, f, indent=2)

    def sum_grades(self,output_path,student_id,results):
        """Actually determines pass,fail, or manual review based on set parameters."""     
        correctness_count = 0
        precentage_avg = 0
        for question in results['grades'].values():
            if question['pass']:
                correctness_count += 1
            precentage_avg += question['percentage']
        precentage_avg = precentage_avg / 8 
        if (correctness_count <= 4):
        #NOTE: This and auto pass are done by student id for sake of data storage, feel free to change. 
            output_path = output_path + "fail/" + student_id  +".json"
        elif ((precentage_avg > 75) and (correctness_count >= 6)): 
            output_path = output_path + "pass/" + student_id + ".json"
        else: 
             #NOTE: Manual review works a bit differently as going by assignment makes more sense for our grader. 
             output_path = output_path + "manual_review/" +  self.assignment + "/" + student_id +".json"     
        return output_path