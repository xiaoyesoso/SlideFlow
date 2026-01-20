import fitz
import json

doc = fitz.open('output.pdf')
page = doc[0]
text_dict = page.get_text('dict')

for block in text_dict['blocks']:
    if block['type'] == 0:
        for line in block['lines']:
            for span in line['spans']:
                print(json.dumps(span, indent=2))
                doc.close()
                exit()
