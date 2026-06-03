"""Main"""""
from grader import Grader 

grading = Grader()
pdf_path = "examples/example_2.pdf"
graderoutput = grading.grade_pdf(pdf_path)
output_path = "results/"
student_id = "2"
# grading.print_to_json(graderoutput,output_path,student_id)
print(grading.build_prompt())